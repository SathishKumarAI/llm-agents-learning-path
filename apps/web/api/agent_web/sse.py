"""Turn agentkit events into server-sent events, and send a failure as an event, not a crash.

Owns: the event JSON (EVENT_TYPES, to_sse) and sse_turn(), with a live view frame after a tool.
Does not own: LangGraph's stream format (agentkit.events), the screenshot (live.py), the routes.
"""

from collections.abc import AsyncIterator
from dataclasses import asdict
from typing import Any

from fastapi.sse import ServerSentEvent
from langgraph.types import Command

from agent_web.live import LiveBrowser
from agentkit.events import Approval, Done, Event, Text, ToolCall, ToolResult, turn_events

EVENT_TYPES: dict[type, str] = {
    Text: "text",
    ToolCall: "tool_call",
    ToolResult: "tool_result",
    Approval: "approval",
    Done: "done",
}


def to_sse(event: Event) -> ServerSentEvent:
    """`event: tool_call` and `data: {"type": "tool_call", "id": ..., ...}`. The type is in both,
    so a client that reads only the data lines still knows what each event is."""
    kind = EVENT_TYPES[type(event)]
    return ServerSentEvent(event=kind, data={"type": kind, **asdict(event)})


async def sse_turn(
    agent: Any,
    request: str | Command,
    thread_id: str,
    seen: set[str],
    live: LiveBrowser | None = None,
) -> AsyncIterator[ServerSentEvent]:
    """One turn as SSE. seen: the IDs of messages already in the thread, so a resume does not
    send the paused tool call a second time (agentkit.events explains why).
    live: after each tool result, a `screenshot` event if the browser did something new."""
    try:
        async for event in turn_events(agent, request, thread_id, seen):
            yield to_sse(event)
            if live is not None and isinstance(event, ToolResult):
                frame = await live.frame()
                if frame is not None:
                    yield ServerSentEvent(event="screenshot", data=frame)
    except Exception as error:  # the 200 is already sent: the client can only get an event now
        yield ServerSentEvent(event="error", data={"type": "error", "message": str(error)})
