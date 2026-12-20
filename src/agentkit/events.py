"""Turn one agent run into plain UI events: text, a tool call, its result, a pause, the end.

Owns: turn_events(), the only place in the repo that knows LangGraph's stream format.
Does not own: how events are shown (the CLI's widgets, the web API's SSE) or the agent (agent.py).
"""

from collections.abc import AsyncIterator
from dataclasses import dataclass
from typing import Any

from langchain_core.messages import AIMessage, ToolMessage
from langgraph.types import Command


@dataclass(frozen=True)
class Text:
    text: str


@dataclass(frozen=True)
class ToolCall:
    id: str
    name: str
    args: dict


@dataclass(frozen=True)
class ToolResult:
    id: str
    content: str
    error: bool = False


@dataclass(frozen=True)
class Done:
    input_tokens: int
    output_tokens: int


@dataclass(frozen=True)
class Approval:
    """The run paused: these calls need the person's yes (lesson 30). Resume with a Command."""

    requests: list[dict]


Event = Text | ToolCall | ToolResult | Approval | Done


async def turn_events(
    agent: Any, request: str | Command, thread_id: str, seen: set[str] | None = None
) -> AsyncIterator[Event]:
    """Run one turn, or resume a paused one. "messages" mode gives the text token by token;
    "updates" mode gives each finished step, so a tool call is shown once, with all its arguments.

    seen: message IDs already shown in this turn. On resume, the approval middleware sends the
    paused AIMessage again; without this set it would give a second panel and count tokens twice.
    """
    config = {"configurable": {"thread_id": thread_id}}
    seen = set() if seen is None else seen
    used_in = used_out = 0
    data_in = {"messages": [("user", request)]} if isinstance(request, str) else request
    stream = agent.astream(data_in, config, stream_mode=["messages", "updates"])
    async for mode, data in stream:
        if mode == "messages":
            chunk, _meta = data
            if isinstance(chunk, AIMessage) and isinstance(chunk.content, str) and chunk.content:
                yield Text(chunk.content)
            continue
        if "__interrupt__" in data:
            yield Approval(data["__interrupt__"][0].value["action_requests"])
            continue
        for update in data.values():  # one entry for each graph node that just finished
            for message in (update or {}).get("messages", []):
                if message.id in seen:
                    continue
                if message.id:
                    seen.add(message.id)
                if isinstance(message, AIMessage):
                    usage = message.usage_metadata or {}
                    used_in += usage.get("input_tokens", 0)
                    used_out += usage.get("output_tokens", 0)
                    for call in message.tool_calls:
                        yield ToolCall(call["id"] or "", call["name"], call["args"])
                elif isinstance(message, ToolMessage):
                    error = message.status == "error"
                    yield ToolResult(message.tool_call_id, str(message.content), error)
    yield Done(used_in, used_out)
