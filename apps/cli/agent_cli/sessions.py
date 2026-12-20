"""Sessions: the saved conversations of the CLI, and how an old one comes back on screen.

Owns: SessionsMixin (open the saver, list threads, read and replace a thread's messages, replay).
Does not own: the commands that use these (commands.py) or how widgets look (widgets.py).
"""

import uuid
from pathlib import Path
from typing import Any

import aiosqlite
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, ToolMessage
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver
from textual.containers import VerticalScroll

from agent_cli.commands import RESUME_LIST, SUMMARY_PREFIX
from agent_cli.widgets import AssistantMessage, ToolPanel, UserMessage


async def open_saver(path: Path | None) -> Any:
    """SQLite on disk, so /resume works after a restart. None (tests): in memory."""
    if path is None:
        return InMemorySaver()
    path.parent.mkdir(parents=True, exist_ok=True)
    saver = AsyncSqliteSaver(await aiosqlite.connect(path))
    await saver.setup()
    return saver


class SessionsMixin:
    """Methods for AgentApp. Needs self.agent (with a checkpointer) and self.thread_id."""

    agent: Any
    thread_id: str

    def _config(self, thread_id: str | None = None) -> dict:
        return {"configurable": {"thread_id": thread_id or self.thread_id}}

    async def history(self, thread_id: str | None = None) -> list[BaseMessage]:
        state = await self.agent.aget_state(self._config(thread_id))
        return list(state.values.get("messages", []))

    async def set_history(self, messages: list[Any]) -> None:
        # as_node="model": the update is the model's last step, so the next turn starts clean.
        await self.agent.aupdate_state(self._config(), {"messages": messages}, as_node="model")

    async def sessions(self) -> list[tuple[str, str]]:
        """(thread_id, first question), newest first, at most RESUME_LIST."""
        ids: dict[str, None] = {}
        async for checkpoint in self.agent.checkpointer.alist(None):  # newest checkpoint first
            ids.setdefault(checkpoint.config["configurable"]["thread_id"], None)
        found = []
        for thread_id in list(ids)[:RESUME_LIST]:
            questions = [
                str(m.content)
                for m in await self.history(thread_id)
                # Found live: after /compact the summary is the first message; it is no title.
                if isinstance(m, HumanMessage) and not str(m.content).startswith(SUMMARY_PREFIX)
            ]
            if questions:
                found.append((thread_id, questions[0]))
        return found

    async def new_thread(self) -> None:
        self.thread_id = uuid.uuid4().hex
        await self.chat_log().remove_children()

    async def open_thread(self, thread_id: str) -> None:
        self.thread_id = thread_id
        await self.chat_log().remove_children()
        await self.replay(await self.history())

    def chat_log(self) -> VerticalScroll:
        # Not "log": Textual's App.log is its logger, and overriding it breaks the app.
        return self.query_one("#log", VerticalScroll)  # type: ignore[attr-defined]

    async def replay(self, messages: list[BaseMessage]) -> None:
        """Draw saved messages with the same widgets as a live turn."""
        log, panels = self.chat_log(), {}
        for message in messages:
            if isinstance(message, HumanMessage):
                await log.mount(UserMessage(f"> {message.content}", markup=False))
            elif isinstance(message, AIMessage):
                if isinstance(message.content, str) and message.content:
                    await log.mount(AssistantMessage(message.content))
                for call in message.tool_calls:
                    panels[call["id"]] = ToolPanel(call["name"], call["args"])
                    await log.mount(panels[call["id"]])
            elif isinstance(message, ToolMessage) and message.tool_call_id in panels:
                panels[message.tool_call_id].set_result(
                    str(message.content), message.status == "error"
                )
        log.scroll_end(animate=False)
