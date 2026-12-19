"""Build an agent with safe defaults: tool errors go to the model, and model calls have a limit.

Owns: the one place where the repo creates an agent, and its default middleware.
Does not own: the tools (agentkit/tools/) or the model (agentkit.models).
"""

from collections.abc import Sequence
from typing import Any

from langchain.agents import create_agent
from langchain.agents.middleware import (
    AgentMiddleware,
    ModelCallLimitMiddleware,
    ToolErrorMiddleware,
)
from langchain_core.language_models import BaseChatModel
from langchain_core.tools import BaseTool

from agentkit import config
from agentkit.models import get_model


def error_to_message(error: Exception, request: Any) -> str:
    """Turn a tool exception into text that the model can read and act on."""
    return f"Error: {error}"


def build_agent(
    model: BaseChatModel | None = None,
    tools: Sequence[BaseTool] = (),
    *,
    system_prompt: str | None = None,
    middleware: Sequence[AgentMiddleware[Any, Any]] = (),
    checkpointer: Any = None,
    max_model_calls: int = config.MAX_MODEL_CALLS,
) -> Any:
    """Return a LangChain agent (a LangGraph graph). Invoke it with {"messages": [...]}."""
    defaults: list[AgentMiddleware[Any, Any]] = [
        # create_agent re-raises tool exceptions by default, which ends the whole run.
        ToolErrorMiddleware(error_to_message),
        ModelCallLimitMiddleware(run_limit=max_model_calls),
    ]
    return create_agent(
        model or get_model(),
        list(tools),
        system_prompt=system_prompt,
        middleware=[*defaults, *middleware],
        checkpointer=checkpointer,
    )
