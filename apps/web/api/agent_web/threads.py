"""Read threads from the checkpointer: the thread list with titles, and one message as JSON.

Owns: list_threads() and message_json().
Does not own: where the history is stored (store.py) or the routes (app.py).
"""

from typing import Any

from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, ToolMessage

from agentkit import config


def title_of(messages: list[BaseMessage]) -> str:
    """The first question, cut short. A thread with no question yet has an empty title."""
    for message in messages:
        if isinstance(message, HumanMessage):
            text = message.text.strip()
            limit = config.THREAD_TITLE_CHARS
            return text if len(text) <= limit else text[: limit - 3] + "..."
    return ""


async def list_threads(saver: Any, only: set[str]) -> list[dict[str, str]]:
    """Each thread in `only` (the user's own) once, newest first: {"id", "title", "updated"}."""
    latest: dict[str, Any] = {}
    # shortcut: reads every checkpoint of every thread. Keep a table of chats when this is slow.
    async for item in saver.alist(None):
        thread = item.config.get("configurable", {})["thread_id"]
        if thread not in only:
            continue
        if thread not in latest or item.checkpoint["ts"] > latest[thread].checkpoint["ts"]:
            latest[thread] = item
    rows = [
        {
            "id": thread,
            "title": title_of(item.checkpoint["channel_values"].get("messages", [])),
            "updated": item.checkpoint["ts"],
        }
        for thread, item in latest.items()
    ]
    return sorted(rows, key=lambda row: row["updated"], reverse=True)  # ISO times sort as text


def message_json(message: BaseMessage) -> dict[str, Any]:
    """{"role": "human" | "ai" | "tool", "content": ...}, plus the tool calls or the call ID."""
    row: dict[str, Any] = {"role": message.type, "content": message.text}
    if isinstance(message, AIMessage) and message.tool_calls:
        row["tool_calls"] = [
            {"id": c["id"], "name": c["name"], "args": c["args"]} for c in message.tool_calls
        ]
    if isinstance(message, ToolMessage):
        row["tool_call_id"] = message.tool_call_id
        row["error"] = message.status == "error"
    return row
