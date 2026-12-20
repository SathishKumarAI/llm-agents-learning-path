"""Turn agentkit events into server-sent events, and send a failure as an event, not a crash.

Owns: the event JSON (EVENT_TYPES, to_sse) and sse_turn(), with a live view frame after a tool,
the cost in the done event, and the "turn" log line (lesson 39).
Does not own: LangGraph's stream format (agentkit.events), the screenshot (live.py), the routes,
the prices (agentkit.costs) or the log format (logs.py).
"""

import time
from collections.abc import AsyncIterator, Callable
from dataclasses import asdict
from typing import Any

from fastapi.sse import ServerSentEvent
from langgraph.types import Command

from agent_web.live import LiveBrowser
from agent_web.logs import log
from agentkit.costs import cost_usd
from agentkit.events import Approval, Done, Event, Text, ToolCall, ToolResult, turn_events

EVENT_TYPES: dict[type, str] = {
    Text: "text",
    ToolCall: "tool_call",
    ToolResult: "tool_result",
    Approval: "approval",
    Done: "done",
}


def to_sse(event: Event, extra: dict[str, Any] | None = None) -> ServerSentEvent:
    """`event: tool_call` and `data: {"type": "tool_call", "id": ..., ...}`. The type is in both,
    so a client that reads only the data lines still knows what each event is."""
    kind = EVENT_TYPES[type(event)]
    return ServerSentEvent(event=kind, data={"type": kind, **asdict(event), **(extra or {})})


async def sse_turn(
    agent: Any,
    request: str | Command,
    thread_id: str,
    seen: set[str],
    live: LiveBrowser | None = None,
    model: str = "",
    on_turn: Callable[[dict[str, Any]], None] | None = None,
) -> AsyncIterator[ServerSentEvent]:
    """One turn as SSE. seen: the IDs of messages already in the thread, so a resume does not
    send the paused tool call a second time (agentkit.events explains why).
    live: after each tool result, a `screenshot` event if the browser did something new.
    model: its name gives the cost in the done event. on_turn: the turn's numbers (metrics)."""
    turn = {"event": "turn", "model": model, "tokens_in": 0, "tokens_out": 0, "tool_calls": 0}
    turn |= {"cost_usd": None, "outcome": "done"}
    start = time.perf_counter()
    try:
        async for event in turn_events(agent, request, thread_id, seen):
            if isinstance(event, ToolCall):
                turn["tool_calls"] += 1
            if isinstance(event, Approval):
                turn["outcome"] = "approval"
            if isinstance(event, Done):
                cost = cost_usd(model, event.input_tokens, event.output_tokens)
                turn |= {"tokens_in": event.input_tokens, "tokens_out": event.output_tokens}
                turn["cost_usd"] = cost
                yield to_sse(event, {"model": model, "cost_usd": cost})
                continue
            yield to_sse(event)
            if live is not None and isinstance(event, ToolResult):
                frame = await live.frame()
                if frame is not None:
                    yield ServerSentEvent(event="screenshot", data=frame)
    except Exception as error:  # the 200 is already sent: the client can only get an event now
        turn["outcome"] = "error"
        turn["error"] = type(error).__name__  # the class only: the text can hold user data
        yield ServerSentEvent(event="error", data={"type": "error", "message": str(error)})
    except BaseException:  # the client went away (Stop): GeneratorExit or a cancel
        turn["outcome"] = "stopped"
        raise
    finally:
        turn["duration_ms"] = round((time.perf_counter() - start) * 1000, 1)
        log.info("turn", extra={"fields": turn})  # numbers only: no message text, no tool args
        if on_turn is not None:
            on_turn(turn)
