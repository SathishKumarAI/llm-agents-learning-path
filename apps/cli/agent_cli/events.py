"""Turn one agent run into four plain UI events: text, a tool call, a tool result, the end.

Owns: turn_events(), the only place in the CLI that knows LangGraph's stream format.
Does not own: how events are shown (widgets.py, app.py) or the agent (agentkit.agent).
"""

from collections.abc import AsyncIterator
from dataclasses import dataclass
from typing import Any

from langchain_core.messages import AIMessage, ToolMessage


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


Event = Text | ToolCall | ToolResult | Done


async def turn_events(agent: Any, text: str, thread_id: str) -> AsyncIterator[Event]:
    """Run one turn. "messages" mode gives the text token by token; "updates" mode gives each
    finished step, so a tool call is shown once, with all its arguments."""
    config = {"configurable": {"thread_id": thread_id}}
    used_in = used_out = 0
    stream = agent.astream(
        {"messages": [("user", text)]}, config, stream_mode=["messages", "updates"]
    )
    async for mode, data in stream:
        if mode == "messages":
            chunk, _meta = data
            if isinstance(chunk, AIMessage) and isinstance(chunk.content, str) and chunk.content:
                yield Text(chunk.content)
            continue
        for update in data.values():  # one entry for each graph node that just finished
            for message in (update or {}).get("messages", []):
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
