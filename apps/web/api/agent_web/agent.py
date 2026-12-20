"""The web agent: file tools on one folder, a calculator, and writes that wait for a yes.

Owns: make_agent() and the system prompt of the web agent.
Does not own: the allow, ask and deny rules (agentkit.permissions) or the checkpointer (store.py).
"""

from pathlib import Path
from typing import Any

from langchain_core.language_models import BaseChatModel

from agentkit import config
from agentkit.agent import build_agent
from agentkit.models import get_model
from agentkit.permissions import default_policy, permission_middleware
from agentkit.tools.calculator import calculator
from agentkit.tools.files import make_file_tools

SYSTEM = (
    "You are a helpful assistant in a web chat. You can read the files in one folder and do "
    "math with the calculator. Read a file before you answer questions about it. If the person "
    "says no to a call, do not try it another way: ask what they want. Answer briefly."
)


def make_agent(
    checkpointer: Any,
    model: BaseChatModel | str = config.LLM_MODEL,
    root: Path = config.WEB_FILES_ROOT,
) -> Any:
    """Reads, lists, searches and math run at once; write_file and edit_file ask first
    (default_policy). No shell: a web page is a bigger risk than your own terminal.
    model: a chat model (tests), or a "<provider>:<model>" name (the web UI's picker)."""
    tools = [*make_file_tools(root), calculator]
    return build_agent(
        get_model(model, temperature=0) if isinstance(model, str) else model,
        tools,
        system_prompt=SYSTEM,
        middleware=permission_middleware(default_policy(), tools),
        checkpointer=checkpointer,  # holds the history, and a paused run until the resume
    )
