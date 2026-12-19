"""Test helpers: a fake chat model that accepts tools, for tests that must not call a real model.

Owns: fakes shared by the lesson tests and the agentkit tests.
Does not own: any code that runs in production.
"""

from collections.abc import Sequence
from typing import Any

from langchain_core.language_models.fake_chat_models import FakeMessagesListChatModel
from langchain_core.messages import AIMessage, BaseMessage


class ToolCallingFake(FakeMessagesListChatModel):
    """Replies with the given messages in order. Records each input. bind_tools returns itself.

    The LangChain fakes raise NotImplementedError on bind_tools, so agents cannot use them.
    """

    calls: list[list[BaseMessage]] = []

    def bind_tools(self, tools: Sequence[Any], **kwargs: Any) -> "ToolCallingFake":  # type: ignore[override]
        return self

    def _generate(self, messages: list[BaseMessage], *args: Any, **kwargs: Any) -> Any:
        self.calls.append(list(messages))
        return super()._generate(messages, *args, **kwargs)


def tool_call(name: str, args: dict, call_id: str = "call_1") -> AIMessage:
    """An AIMessage that asks for one tool call, as a real model would send it."""
    return AIMessage(content="", tool_calls=[{"name": name, "args": args, "id": call_id}])


def fake_model(*replies: AIMessage | str) -> ToolCallingFake:
    """A ToolCallingFake that gives these replies in order. A str becomes an AIMessage."""
    messages: list[BaseMessage] = [AIMessage(r) if isinstance(r, str) else r for r in replies]
    return ToolCallingFake(responses=messages, calls=[])
