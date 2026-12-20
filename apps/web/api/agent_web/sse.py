"""Turn agentkit events into server-sent events, and send a failure as an event, not a crash.

Owns: the event JSON (EVENT_TYPES, to_sse) and sse_turn().
Does not own: LangGraph's stream format (agentkit.events) or the routes (app.py).
"""

from collections.abc import AsyncIterator
from dataclasses import asdict
from typing import Any

from fastapi.sse import ServerSentEvent
from langgraph.types import Command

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
    agent: Any, request: str | Command, thread_id: str, seen: set[str]
) -> AsyncIterator[ServerSentEvent]:
    """One turn as SSE. seen: the IDs of messages already in the thread, so a resume does not
    send the paused tool call a second time (agentkit.events explains why)."""
    try:
        async for event in turn_events(agent, request, thread_id, seen):
            yield to_sse(event)
    except Exception as error:  # the 200 is already sent: the client can only get an event now
        yield ServerSentEvent(event="error", data={"type": "error", "message": str(error)})
