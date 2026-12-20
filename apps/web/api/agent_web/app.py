"""The web API: threads, one agent turn streamed as server-sent events, approvals, and files.

Owns: create_app() (the routes and the app's lifetime), the model list that the UI picks from,
and main() (the `agent-web` command).
Does not own: the event JSON (sse.py), the agent (agent.py), the history (store.py, threads.py),
the upload rules and the file store (files.py), or the browser (live.py).
"""

import argparse
import asyncio
import sys
import uuid
from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager
from typing import Annotated, Any, Literal

import uvicorn
from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.sse import EventSourceResponse, ServerSentEvent
from langchain_core.embeddings import Embeddings
from langgraph.types import Command
from pydantic import BaseModel, Field
from starlette.datastructures import UploadFile

from agent_web.agent import WebTools, make_agent
from agent_web.files import ThreadFiles, UploadError, check_upload
from agent_web.live import LiveBrowser
from agent_web.sse import sse_turn
from agent_web.store import open_checkpointer
from agent_web.threads import list_threads, message_json
from agentkit import config
from agentkit.models import get_embeddings

# A checkpointer, the shared tools and a model name in, an agent out.
AgentFactory = Callable[[Any, WebTools, str], Any]


class NewMessage(BaseModel):
    text: str = Field(min_length=1)
    model: str | None = None  # a name from GET /models; None = the first one


class Decision(BaseModel):
    type: Literal["approve", "reject"]
    message: str | None = None  # for a reject: what the model is told


class Resume(BaseModel):
    decisions: list[Decision] = Field(min_length=1)  # one for each paused call, in order
    model: str | None = None  # the model that answers after the tool runs


async def _state(request: Request, thread_id: str) -> Any:
    return await request.app.state.agent.aget_state({"configurable": {"thread_id": thread_id}})


def _agent_for(request: Request, name: str | None) -> Any:
    """The agent for one model from the server's list, made at its first use. All of them share
    one checkpointer, so a thread can change its model between two messages."""
    models = request.app.state.models
    name = name or models[0]
    if name not in models:
        raise HTTPException(422, f"Unknown model {name!r}. Pick one from GET /models.")
    agents = request.app.state.agents
    if name not in agents:
        state = request.app.state
        agents[name] = state.agent_factory(state.saver, state.web, name)
    return agents[name]


def _ids(state: Any) -> set[str]:
    return {m.id for m in state.values.get("messages", []) if m.id}


# The checks are dependencies, not code in the route: FastAPI runs them before the stream
# starts, so a bad request still gets a real 409 or 422, not a 200 with an error event.
async def idle_thread(thread_id: str, request: Request) -> set[str]:
    state = await _state(request, thread_id)
    if state.interrupts:
        raise HTTPException(409, "This thread waits for an approval. POST to its /resume first.")
    return _ids(state)


async def paused_thread(thread_id: str, body: Resume, request: Request) -> set[str]:
    state = await _state(request, thread_id)
    if not state.interrupts:
        raise HTTPException(409, "Nothing to resume: this thread does not wait for an approval.")
    asked = len(state.interrupts[0].value["action_requests"])
    if len(body.decisions) != asked:
        raise HTTPException(422, f"Send {asked} decisions, one for each paused call.")
    return _ids(state)


async def message_agent(body: NewMessage, request: Request) -> Any:
    return _agent_for(request, body.model)


async def resume_agent(body: Resume, request: Request) -> Any:
    return _agent_for(request, body.model)


def create_app(
    agent_factory: AgentFactory = make_agent,
    database_url: str = config.DATABASE_URL,
    models: list[str] = config.WEB_MODELS,
    embeddings: Embeddings | None = None,
    browser_sites: list[str] = config.WEB_BROWSER_SITES,
) -> FastAPI:
    """Tests pass a factory with a scripted model, and fake embeddings. The default is the real
    web agent with EMBED_MODEL. browser_sites: "host:port" pairs; empty = no browser tools."""

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        live = LiveBrowser(browser_sites)  # Chromium starts at the first browser call, not here
        app.state.web = WebTools(ThreadFiles(embeddings or get_embeddings()), live)
        try:
            async with open_checkpointer(database_url) as saver:  # one for the app's lifetime
                app.state.saver = saver
                # This one also reads the state of any thread.
                app.state.agent = agent_factory(saver, app.state.web, models[0])
                app.state.agents = {models[0]: app.state.agent}
                yield
        finally:
            await asyncio.to_thread(live.close)  # stops Chromium if it started

    app = FastAPI(title="agent web API", lifespan=lifespan)
    app.state.models = models
    app.state.agent_factory = agent_factory

    @app.get("/healthz")
    async def healthz() -> dict[str, str]:
        return {"status": "ok", "history": "postgres" if database_url else "memory"}

    @app.get("/models")
    async def model_names() -> list[str]:
        return models

    @app.post("/threads", status_code=201)
    async def new_thread() -> dict[str, str]:
        # Nothing is saved yet: a thread exists in the history from its first message.
        return {"id": uuid.uuid4().hex}

    @app.get("/threads")
    async def threads(request: Request) -> list[dict[str, str]]:
        return await list_threads(request.app.state.saver)

    @app.get("/threads/{thread_id}/messages")
    async def messages(thread_id: str, request: Request) -> list[dict[str, Any]]:
        state = await _state(request, thread_id)
        return [message_json(m) for m in state.values.get("messages", [])]

    @app.get("/threads/{thread_id}/pending")
    async def pending(thread_id: str, request: Request) -> dict[str, list[dict[str, Any]]]:
        """The calls that wait for Approve or Reject; empty if none. After a reload, the page
        asks this, so it can show the approval card again (and not get a 409 on the next send)."""
        state = await _state(request, thread_id)
        asked = state.interrupts[0].value["action_requests"] if state.interrupts else []
        return {"requests": asked}

    @app.get("/threads/{thread_id}/files")
    async def files(thread_id: str, request: Request) -> list[dict[str, object]]:
        return request.app.state.web.files.listed(thread_id)

    @app.post("/threads/{thread_id}/files", status_code=201)
    async def upload(thread_id: str, request: Request) -> dict[str, object]:
        """One file in the form field `file`. Not an UploadFile parameter: FastAPI would read the
        whole body before any check. Here a body that is too large is refused unread."""
        try:
            size = int(request.headers.get("content-length", ""))
        except ValueError:
            raise HTTPException(411, "Send the file with a Content-Length header.") from None
        if size > config.UPLOAD_MAX_BYTES + config.UPLOAD_FORM_OVERHEAD:
            raise HTTPException(413, f"The limit is {config.UPLOAD_MAX_BYTES:,} bytes.")
        form = await request.form(max_files=1, max_fields=1)
        file = form.get("file")
        if not isinstance(file, UploadFile):
            raise HTTPException(422, "Send one file in a form field named 'file'.")
        data = await file.read(config.UPLOAD_MAX_BYTES + 1)  # one byte more shows "too large"
        try:
            name, text = check_upload(file.filename or "", data)
            return await request.app.state.web.files.add(thread_id, name, text)
        except UploadError as error:
            raise HTTPException(error.status, str(error)) from None
        except Exception as error:  # the embedding model: Ollama stopped, model not pulled
            raise HTTPException(502, f"Could not embed the file: {error}") from None

    @app.delete("/threads/{thread_id}", status_code=204)
    async def delete_thread(thread_id: str, request: Request) -> Response:
        await request.app.state.saver.adelete_thread(thread_id)
        request.app.state.web.files.drop(thread_id)
        return Response(status_code=204)

    @app.post("/threads/{thread_id}/messages", response_class=EventSourceResponse)
    async def post_message(
        thread_id: str,
        body: NewMessage,
        request: Request,
        seen: Annotated[set[str], Depends(idle_thread)],
        agent: Annotated[Any, Depends(message_agent)],
    ) -> AsyncIterator[ServerSentEvent]:
        async for event in sse_turn(agent, body.text, thread_id, seen, request.app.state.web.live):
            yield event

    @app.post("/threads/{thread_id}/resume", response_class=EventSourceResponse)
    async def resume(
        thread_id: str,
        body: Resume,
        request: Request,
        seen: Annotated[set[str], Depends(paused_thread)],
        agent: Annotated[Any, Depends(resume_agent)],
    ) -> AsyncIterator[ServerSentEvent]:
        decisions = [
            {"type": "approve"}
            if d.type == "approve"
            else {"type": "reject", "message": d.message or "The person said no to this call."}
            for d in body.decisions
        ]
        command = Command(resume={"decisions": decisions})
        async for event in sse_turn(agent, command, thread_id, seen, request.app.state.web.live):
            yield event

    return app


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="agent-web", description="The agent's web API.")
    parser.add_argument("--port", type=int, default=config.WEB_PORT)
    args = parser.parse_args(sys.argv[1:] if argv is None else argv)
    uvicorn.run(
        "agent_web.app:create_app",
        factory=True,
        host=config.WEB_HOST,
        port=args.port,
        # psycopg's async mode cannot use Windows' default ProactorEventLoop. This one works on all.
        loop="asyncio:SelectorEventLoop",
    )


if __name__ == "__main__":
    main()
