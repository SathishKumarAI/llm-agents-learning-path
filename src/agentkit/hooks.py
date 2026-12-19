"""Hooks: commands that run before and after each tool call, set in a JSON file (Claude Code style).

Owns: load_hooks() and hook_middleware(): PreToolUse can block a call, PostToolUse can add feedback.
Does not own: what a hook checks (the hook scripts) or the allow/ask/deny policy (permissions.py).
"""

import asyncio
import json
import os
import re
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from langchain.agents.middleware import AgentMiddleware
from langchain_core.messages import ToolMessage

from agentkit import config
from agentkit.expand import expand_variables
from agentkit.tools.shell import run_process


def load_hooks(path: Path, env: Mapping[str, str] | None = None) -> dict[str, Any]:
    """Read {"hooks": {"PreToolUse": [...], "PostToolUse": [...]}}; expand ${NAME} from env."""
    raw = json.loads(path.read_text(encoding="utf-8")).get("hooks", {})
    return expand_variables(raw, os.environ if env is None else env, f"hooks in {path.name}")


def _commands(hooks: dict[str, Any], event: str, tool_name: str) -> list[str]:
    """The commands for this event whose matcher (a regular expression) matches the tool name."""
    commands = []
    for group in hooks.get(event, []):
        if re.fullmatch(group.get("matcher") or ".*", tool_name):
            commands += [h["command"] for h in group.get("hooks", []) if h.get("type") == "command"]
    return commands


class HookMiddleware(AgentMiddleware):
    """Runs the hooks around every tool call, in sync and in async agents.

    PreToolUse: exit 0 lets the call run. Any other exit, or a timeout, blocks it, and stderr is
    the reason that the model reads. (Claude Code blocks only on exit 2; here a hook that crashes
    also blocks, because a broken safety check must not let calls through.)
    PostToolUse: runs after the tool. Exit 2 adds stderr to the result as feedback for the model.
    """

    def __init__(self, hooks: dict[str, Any], cwd: Path, timeout_s: int) -> None:
        super().__init__()
        self.hooks, self.cwd, self.timeout_s = hooks, cwd, timeout_s

    def _before(self, call: dict[str, Any]) -> ToolMessage | None:
        """Run the PreToolUse hooks. Return a block message, or None to let the call run."""
        payload = {
            "hook_event_name": "PreToolUse",
            "tool_name": call["name"],
            "tool_input": call["args"],
        }
        for command in _commands(self.hooks, "PreToolUse", call["name"]):
            code, _, stderr = run_process(
                command, self.cwd, self.timeout_s, stdin=json.dumps(payload)
            )
            if code != 0:
                reason = stderr.strip() or (
                    f"hook timed out after {self.timeout_s} s" if code is None
                    else f"hook failed with exit {code}"
                )  # fmt: skip
                return ToolMessage(
                    content=f"Blocked by hook: {reason}",
                    tool_call_id=call["id"],
                    name=call["name"],
                    status="error",
                )
        return None

    def _after(self, call: dict[str, Any], result: Any) -> Any:
        """Run the PostToolUse hooks. Exit 2 adds the hook's stderr to the result."""
        payload = {
            "hook_event_name": "PostToolUse",
            "tool_name": call["name"],
            "tool_input": call["args"],
            "tool_response": str(result.content),
        }
        for command in _commands(self.hooks, "PostToolUse", call["name"]):
            code, _, stderr = run_process(
                command, self.cwd, self.timeout_s, stdin=json.dumps(payload)
            )
            if code == 2 and stderr.strip():
                result = ToolMessage(
                    content=f"{result.content}\n\nHook feedback: {stderr.strip()}",
                    tool_call_id=result.tool_call_id,
                    name=result.name,
                    status=result.status,
                )
        return result

    def wrap_tool_call(self, request: Any, handler: Any) -> Any:
        return self._before(request.tool_call) or self._after(request.tool_call, handler(request))

    async def awrap_tool_call(self, request: Any, handler: Any) -> Any:
        # Async agents (all MCP agents) come here. The hook processes run in a worker thread,
        # so the event loop is not blocked while a hook runs.
        blocked = await asyncio.to_thread(self._before, request.tool_call)
        if blocked:
            return blocked
        result = await handler(request)
        return await asyncio.to_thread(self._after, request.tool_call, result)


def hook_middleware(
    hooks: dict[str, Any], cwd: Path, timeout_s: int = config.HOOK_TIMEOUT_S
) -> HookMiddleware:
    """The middleware that runs these hooks, in the folder cwd."""
    return HookMiddleware(hooks, cwd, timeout_s)
