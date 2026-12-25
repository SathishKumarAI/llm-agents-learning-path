"""The request bodies, and the checks that FastAPI runs before a route: owner, rate, thread state.

Owns: NewMessage, Resume, own_thread(), turn_budget(), idle_thread(), paused_thread(), the agent
for a model (message_agent, resume_agent), and the OWNED and COSTS lists of route dependencies.
Does not own: the routes (app.py), the token check (auth.py) or the bucket itself (limits.py).
"""

import asyncio
import time
from dataclasses import dataclass
from typing import Annotated, Any, Literal

from fastapi import Depends, HTTPException, Request
from pydantic import BaseModel, Field

from agent_web.agent import WebTools
from agent_web.auth import User, current_user
from agent_web.limits import take
from agent_web.live import LiveBrowser
from agentkit import config


class NewMessage(BaseModel):
    text: str = Field(min_length=1, max_length=config.MESSAGE_MAX_CHARS)
    model: str | None = None  # a name from GET /models; None = the first one


class Decision(BaseModel):
    type: Literal["approve", "reject"]
    # For a reject: what the model is told.
    message: str | None = Field(None, max_length=config.MESSAGE_MAX_CHARS)


class Resume(BaseModel):
    decisions: list[Decision] = Field(min_length=1)  # one for each paused call, in order
    model: str | None = None  # the model that answers after the tool runs


async def thread_state(request: Request, thread_id: str) -> Any:
    return await request.app.state.agent.aget_state({"configurable": {"thread_id": thread_id}})


@dataclass(frozen=True)
class Picked:
    name: str  # for the cost and the logs (lesson 39)
    agent: Any
    live: LiveBrowser  # the user's own browser, for the live view frames


async def _agent_for(request: Request, user: User, name: str | None) -> Picked:
    """The agent for one user and one model from the server's list, made at its first use. Each
    user has their own browser (issue #49): their agent clicks and their live view shows only
    their page. All agents share one checkpointer, so a thread can change its model."""
    models: list[str] = request.app.state.models
    name = name or models[0]
    if name not in models:
        raise HTTPException(422, f"Unknown model {name!r}. Pick one from GET /models.")
    state = request.app.state
    web = state.webs.get(user.id)
    if web is None:  # Chromium starts at the first browser call, not here
        web = state.webs[user.id] = WebTools(
            state.web.files, LiveBrowser(state.browser_sites), user.id
        )
    now = time.monotonic()
    for idle in [w.live for w in state.webs.values() if w.live.idle(now)]:
        await asyncio.to_thread(idle.browser.stop)  # a stop can take 0.1 s: not on the loop
    web.live.used = now
    key = (user.id, name)
    if key not in state.agents:
        state.agents[key] = state.agent_factory(state.saver, web, name)
    return Picked(name, state.agents[key], web.live)


def _ids(state: Any) -> set[str]:
    return {m.id for m in state.values.get("messages", []) if m.id}


SignedIn = Annotated[User, Depends(current_user)]


async def own_thread(thread_id: str, request: Request, user: SignedIn) -> str:
    """404 for a thread of another user, the same as for no thread. A 403 would tell a caller
    that the ID exists. Every route with {thread_id} depends on this (a test checks it)."""
    if await request.app.state.accounts.owner(thread_id) != user.id:
        raise HTTPException(404, "No such thread.")
    return thread_id


async def turn_budget(request: Request, user: SignedIn) -> None:
    """A turn or an upload costs model or embedding time: each takes one token of the user's."""
    take(request.app.state.turn_limit, user.id)


OWNED = [Depends(own_thread)]
COSTS = [Depends(own_thread), Depends(turn_budget)]  # the owner check first: a 404 costs nothing


# The checks are dependencies, not code in the route: FastAPI runs them before the stream
# starts, so a bad request still gets a real 409 or 422, not a 200 with an error event.
async def idle_thread(thread_id: str, request: Request) -> set[str]:
    state = await thread_state(request, thread_id)
    if state.interrupts:
        raise HTTPException(409, "This thread waits for an approval. POST to its /resume first.")
    return _ids(state)


async def paused_thread(thread_id: str, body: Resume, request: Request) -> set[str]:
    state = await thread_state(request, thread_id)
    if not state.interrupts:
        raise HTTPException(409, "Nothing to resume: this thread does not wait for an approval.")
    asked = len(state.interrupts[0].value["action_requests"])
    if len(body.decisions) != asked:
        raise HTTPException(422, f"Send {asked} decisions, one for each paused call.")
    return _ids(state)


async def message_agent(body: NewMessage, request: Request, user: SignedIn) -> Picked:
    return await _agent_for(request, user, body.model)


async def resume_agent(body: Resume, request: Request, user: SignedIn) -> Picked:
    return await _agent_for(request, user, body.model)
