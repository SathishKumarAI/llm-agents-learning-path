"""Subagents: wrap an agent as a tool, so a supervisor agent can hand it a task.

Owns: make_subagent_tool().
Does not own: which subagents exist (the lesson or the app decides) or their tools.
"""

from collections.abc import Callable
from typing import Any

from langchain_core.messages import BaseMessage
from langchain_core.tools import BaseTool, StructuredTool


def make_subagent_tool(
    name: str,
    description: str,
    agent: Any,
    on_done: Callable[[list[BaseMessage]], None] | None = None,
) -> BaseTool:
    """A tool that runs `agent` on one task and returns only its final answer.

    The subagent starts with an empty history (it gets the task, nothing else), and the
    supervisor gets one short result (not the subagent's steps). That keeps both contexts small.
    """

    def run(task: str) -> str:
        messages = agent.invoke({"messages": [("user", task)]})["messages"]
        if on_done:
            on_done(messages)  # for logs and token counts; the supervisor never sees these
        return str(messages[-1].content)

    return StructuredTool.from_function(run, name=name, description=description)
