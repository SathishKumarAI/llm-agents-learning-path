"""Permissions: decide allow, ask or deny for each tool call, and the middleware that enforces it.

Owns: the policy rules, the shell deny list, and the two middleware (deny, ask a person).
Does not own: how the person is asked (the CLI and the website show the question; lesson 30, 36).
"""

import re
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from typing import Any, Literal

from langchain.agents.middleware import (
    AgentMiddleware,
    HumanInTheLoopMiddleware,
    InterruptOnConfig,
)
from langchain_core.messages import ToolMessage
from langchain_core.tools import BaseTool

Decision = Literal["allow", "ask", "deny"]

SHELL_TOOL = "run_command"
# The only tools that run in plan mode (lesson 32): they read, or they only plan.
READ_ONLY_TOOLS = frozenset(
    {
        "read_file",
        "list_files",
        "search",
        "calculator",
        "write_todos",
        "load_skill",
        "read_skill_file",
    }
)

# Commands that are never run, whatever the person says. Checked before every other rule.
DENY_PATTERNS = [
    r"\brm\s+-[a-z]*r[a-z]*f?\s+(/|~|\*|[a-z]:\\)",  # rm -rf of a root, home or drive
    r"\b(curl|wget)\b.*\|\s*(sh|bash|zsh|pwsh|powershell)\b",  # download and run
    r"\bsudo\b",
    r"\bgit\s+push\b.*--force",
    r"\bformat\s+[a-z]:",
    r"\bdel\s+/s\b",
    r"\b(shutdown|reboot|mkfs)\b",
    r":\(\)\s*\{",  # fork bomb
]

# Characters that join or redirect commands. A safe prefix plus one of these is not safe.
SHELL_JOINERS = re.compile(r"[;&|`$<>\n]")


@dataclass
class Policy:
    allow_tools: set[str]  # run with no question; every other tool asks
    allow_command_prefixes: list[str]
    allowed_commands: set[str] = field(default_factory=set)  # exact commands, from "always allow"
    # Tools that ask only when this check of the arguments gives a reason, else run (lesson 36:
    # a click asks only on a risky button). The reason is the question that the person sees.
    # The check must give the same answer again on resume.
    ask_if: dict[str, Callable[[dict[str, Any]], str | None]] = field(default_factory=dict)
    deny: list[re.Pattern] = field(
        default_factory=lambda: [re.compile(p, re.IGNORECASE) for p in DENY_PATTERNS]
    )
    plan_mode: bool = False  # on: only READ_ONLY_TOOLS run, even if "always" allowed others

    def decide(self, name: str, args: dict[str, Any]) -> Decision:
        if name == SHELL_TOOL:
            return self._decide_command(str(args.get("command", "")))
        if name in self.allow_tools:
            return "allow"
        if name in self.ask_if:
            return "ask" if self.ask_if[name](args) else "allow"
        return "ask"  # write_file, edit_file, and any tool that the policy does not know

    def _decide_command(self, command: str) -> Decision:
        if any(p.search(command) for p in self.deny):
            return "deny"
        if command in self.allowed_commands:
            return "allow"
        text = command.strip()
        if SHELL_JOINERS.search(text):  # "pytest && curl ... | sh" must not pass as "pytest"
            return "ask"
        if any(text == p or text.startswith(p + " ") for p in self.allow_command_prefixes):
            return "allow"
        return "ask"

    def always_allow(self, name: str, args: dict[str, Any]) -> None:
        """The person said "always" for this call. For the shell, only this exact command."""
        if name == SHELL_TOOL:
            self.allowed_commands.add(str(args.get("command", "")))
        else:
            self.allow_tools.add(name)


def default_policy() -> Policy:
    return Policy(
        # Reads only. load_skill and read_skill_file read a skill's own files (lesson 33).
        allow_tools={
            "read_file",
            "list_files",
            "search",
            "calculator",
            "load_skill",
            "read_skill_file",
        },
        allow_command_prefixes=[
            "pytest",
            "python -m pytest",
            "git status",
            "git diff",
            "git log",
            "ls",
            "dir",
            "ruff check",
        ],
    )


def permission_middleware(
    policy: Policy, tools: Sequence[BaseTool]
) -> list[AgentMiddleware[Any, Any]]:
    """Deny first, then ask a person for "ask" calls. The agent needs a checkpointer to pause."""

    def needs_a_person(request) -> bool:
        call = request.tool_call
        # In plan mode DenyMiddleware refuses the call anyway: a question first would be noise.
        return not policy.plan_mode and policy.decide(call["name"], call["args"]) == "ask"

    def reason(tool_call: Any, state: Any, runtime: Any) -> str:  # the names of HITL's protocol
        return policy.ask_if[tool_call["name"]](tool_call["args"]) or tool_call["name"]

    def rule(name: str) -> InterruptOnConfig:
        config = InterruptOnConfig(allowed_decisions=["approve", "reject"], when=needs_a_person)
        if name in policy.ask_if:  # the reason is the question; else the default text
            config["description"] = reason
        return config

    ask = HumanInTheLoopMiddleware({t.name: rule(t.name) for t in tools})
    return [DenyMiddleware(policy), ask]


class DenyMiddleware(AgentMiddleware):
    """Refuse a denied call before it runs, in sync and in async agents (MCP agents are async)."""

    def __init__(self, policy: Policy) -> None:
        super().__init__()
        self.policy = policy

    def _refusal(self, call: dict[str, Any]) -> ToolMessage | None:
        if self.policy.plan_mode and call["name"] not in READ_ONLY_TOOLS:
            content = (
                f"Plan mode is on: {call['name']} does not run. Describe this change in the plan. "
                "The person turns plan mode off with /plan when the plan is good."
            )
        elif self.policy.decide(call["name"], call["args"]) == "deny":
            content = f"Denied by policy: {call['name']} {call['args']} is never allowed."
        else:
            return None
        return ToolMessage(
            content=content,
            tool_call_id=call["id"],
            name=call["name"],
            status="error",
        )

    def wrap_tool_call(self, request: Any, handler: Any) -> Any:
        return self._refusal(request.tool_call) or handler(request)

    async def awrap_tool_call(self, request: Any, handler: Any) -> Any:
        return self._refusal(request.tool_call) or await handler(request)
