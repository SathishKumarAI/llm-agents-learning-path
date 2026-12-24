"""The web API: threads, one agent turn streamed as server-sent events, approvals, and files.

Owns: create_app() (the routes, the middleware and the app's lifetime), the model list that the
UI picks from, and main() (the `agent-web` command).
Does not own: the event JSON (sse.py), the agent (agent.py), the history (store.py, threads.py),
the upload rules and the file store (files.py), the browser (live.py), the login (auth.py), the
users (accounts.py), the limits (limits.py), the checks before a route (checks.py), the logs
(logs.py) or the metrics (metrics.py).
"""

import argparse
import asyncio
import sys
import uuid
from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager
from typing import Annotated, Any

import uvicorn
from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.sse import EventSourceResponse, ServerSentEvent
from langchain_core.embeddings import Embeddings
from langgraph.types import Command
from starlette.datastructures import UploadFile

from agent_web.accounts import accounts_for
from agent_web.agent import WebTools, make_agent
from agent_web.auth import Tokens, current_user
from agent_web.auth import router as auth_router
from agent_web.checks import (
    COSTS,
    OWNED,
    NewMessage,
    Picked,
    Resume,
    SignedIn,
    idle_thread,
    message_agent,
    paused_thread,
    resume_agent,
    thread_state,
)
from agent_web.files import ThreadFiles, UploadError, check_upload
from agent_web.limits import BodyLimit, TokenBucket
from agent_web.live import LiveBrowser
from agent_web.logs import RequestLog, configure_logging
from agent_web.metrics import Metrics, metrics_route
from agent_web.sse import sse_turn
from agent_web.store import open_checkpointer
from agent_web.threads import list_threads, message_json
from agentkit import config
from agentkit.models import get_embeddings
from agentkit.tracing import enable_tracing

# A checkpointer, the shared tools and a model name in, an agent out.
AgentFactory = Callable[[Any, WebTools, str], Any]


def create_app(
    agent_factory: AgentFactory = make_agent,
    database_url: str = config.DATABASE_URL,
    models: list[str] = config.WEB_MODELS,
    embeddings: Embeddings | None = None,
    browser_sites: list[str] = config.WEB_BROWSER_SITES,
    jwt_secret: str | None = None,
    allow_register: bool = config.WEB_REGISTER,
    cors_origins: list[str] = config.WEB_CORS_ORIGINS,
    metrics_token: str | None = None,
) -> FastAPI:
    """Tests pass a factory with a scripted model, and fake embeddings. The default is the real
    web agent with EMBED_MODEL. browser_sites: "host:port" pairs; empty = no browser tools.
    jwt_secret: None = JWT_SECRET, read now. A missing or short one stops the start here.
    metrics_token: None = METRICS_TOKEN, read now. Empty = GET /metrics is off."""
    tokens = Tokens(config.JWT_SECRET if jwt_secret is None else jwt_secret)
    configure_logging()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        enable_tracing()  # lesson 27: MLflow traces of each run, only when TRACING_URI is set
        # The file store is shared (each thread has its own files). The browser is per user
        # (checks.py, issue #49); this one has no sites, for the agent that only reads state.
        app.state.web = WebTools(ThreadFiles(embeddings or get_embeddings()), LiveBrowser([]))
        app.state.webs = {}  # user ID -> that user's WebTools
        try:
            async with open_checkpointer(database_url) as saver:  # one for the app's lifetime
                app.state.saver = saver
                app.state.accounts = accounts_for(saver)
                await app.state.accounts.setup()
                # This one only reads the state of a thread. Turns use the user's own agent.
                app.state.agent = agent_factory(saver, app.state.web, models[0])
                app.state.agents = {}  # (user ID, model) -> agent
                yield
        finally:
            for web in [app.state.web, *app.state.webs.values()]:
                await asyncio.to_thread(web.live.close)  # stops Chromium if it started

    app = FastAPI(title="agent web API", lifespan=lifespan)
    app.state.models = models
    app.state.browser_sites = browser_sites
    app.state.agent_factory = agent_factory
    app.state.tokens = tokens
    app.state.allow_register = allow_register
    app.state.turn_limit = TokenBucket(config.TURN_BURST, config.TURN_PER_MIN)
    app.state.login_limit = TokenBucket(config.LOGIN_BURST, config.LOGIN_PER_MIN)
    app.state.metrics = Metrics()
    app.state.metrics_token = config.METRICS_TOKEN if metrics_token is None else metrics_token
    app.include_router(auth_router)
    app.add_api_route("/metrics", metrics_route, methods=["GET"], include_in_schema=False)
    # The upload route has a larger limit, and its own check of the file (files.py).
    upload_limit = config.UPLOAD_MAX_BYTES + config.UPLOAD_FORM_OVERHEAD
    app.add_middleware(
        BodyLimit,
        limit_for=lambda path: (
            upload_limit if path.endswith("/files") else config.WEB_MAX_BODY_BYTES
        ),
    )
    if cors_origins:  # added last, so it is outermost: a 413 or a 429 also has the CORS headers
        app.add_middleware(
            CORSMiddleware,
            allow_origins=cors_origins,
            allow_methods=["GET", "POST", "DELETE"],
            allow_headers=["authorization", "content-type", config.REQUEST_ID_HEADER],
            expose_headers=[config.REQUEST_ID_HEADER],
        )
    # Last, so outermost: every response gets X-Request-ID, and a 413 or 429 is logged too.
    app.add_middleware(RequestLog, on_done=app.state.metrics.request_done)

    @app.get("/healthz")
    async def healthz() -> dict[str, str]:
        return {"status": "ok", "history": "postgres" if database_url else "memory"}

    @app.get("/models", dependencies=[Depends(current_user)])
    async def model_names() -> list[str]:
        return models

    @app.post("/threads", status_code=201)
    async def new_thread(request: Request, user: SignedIn) -> dict[str, str]:
        # The owner is saved now. The history has the thread from its first message.
        thread_id = uuid.uuid4().hex
        await request.app.state.accounts.claim(thread_id, user.id)
        return {"id": thread_id}

    @app.get("/threads")
    async def threads(request: Request, user: SignedIn) -> list[dict[str, str]]:
        mine = await request.app.state.accounts.threads_of(user.id)
        return await list_threads(request.app.state.saver, mine)

    @app.get("/threads/{thread_id}/messages", dependencies=OWNED)
    async def messages(thread_id: str, request: Request) -> list[dict[str, Any]]:
        state = await thread_state(request, thread_id)
        return [message_json(m) for m in state.values.get("messages", [])]

    @app.get("/threads/{thread_id}/pending", dependencies=OWNED)
    async def pending(thread_id: str, request: Request) -> dict[str, list[dict[str, Any]]]:
        """The calls that wait for Approve or Reject; empty if none. After a reload, the page
        asks this, so it can show the approval card again (and not get a 409 on the next send)."""
        state = await thread_state(request, thread_id)
        asked = state.interrupts[0].value["action_requests"] if state.interrupts else []
        return {"requests": asked}

    @app.get("/threads/{thread_id}/files", dependencies=OWNED)
    async def files(thread_id: str, request: Request) -> list[dict[str, object]]:
        return request.app.state.web.files.listed(thread_id)

    @app.post("/threads/{thread_id}/files", status_code=201, dependencies=COSTS)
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

    @app.delete("/threads/{thread_id}", status_code=204, dependencies=OWNED)
    async def delete_thread(thread_id: str, request: Request) -> Response:
        await request.app.state.saver.adelete_thread(thread_id)
        request.app.state.web.files.drop(thread_id)
        await request.app.state.accounts.forget(thread_id)
        return Response(status_code=204)

    @app.post(
        "/threads/{thread_id}/messages", response_class=EventSourceResponse, dependencies=COSTS
    )
    async def post_message(
        thread_id: str,
        body: NewMessage,
        request: Request,
        seen: Annotated[set[str], Depends(idle_thread)],
        picked: Annotated[Picked, Depends(message_agent)],
    ) -> AsyncIterator[ServerSentEvent]:
        state = request.app.state
        turn = sse_turn(
            picked.agent, body.text, thread_id, seen, picked.live, picked.name,
            state.metrics.turn_done,
        )  # fmt: skip
        async for event in turn:
            yield event

    @app.post("/threads/{thread_id}/resume", response_class=EventSourceResponse, dependencies=COSTS)
    async def resume(
        thread_id: str,
        body: Resume,
        request: Request,
        seen: Annotated[set[str], Depends(paused_thread)],
        picked: Annotated[Picked, Depends(resume_agent)],
    ) -> AsyncIterator[ServerSentEvent]:
        decisions = [
            {"type": "approve"}
            if d.type == "approve"
            else {"type": "reject", "message": d.message or "The person said no to this call."}
            for d in body.decisions
        ]
        command = Command(resume={"decisions": decisions})
        state = request.app.state
        turn = sse_turn(
            picked.agent, command, thread_id, seen, picked.live, picked.name,
            state.metrics.turn_done,
        )  # fmt: skip
        async for event in turn:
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
        access_log=False,  # logs.py writes one JSON line for each request instead
    )


if __name__ == "__main__":
    main()
