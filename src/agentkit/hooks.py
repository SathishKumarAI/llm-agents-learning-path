"""Hooks: commands that run before and after each tool call, set in a JSON file (Claude Code style).

Owns: load_hooks() and hook_middleware(): PreToolUse can block a call, PostToolUse can add feedback.
Does not own: what a hook checks (the hook scripts) or the allow/ask/deny policy (permissions.py).
"""

import json
import os
import re
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from langchain.agents.middleware import wrap_tool_call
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


def hook_middleware(
    hooks: dict[str, Any], cwd: Path, timeout_s: int = config.HOOK_TIMEOUT_S
) -> Any:
    """Middleware that runs the hooks around every tool call.

    PreToolUse: exit 0 lets the call run. Any other exit, or a timeout, blocks it, and stderr is
    the reason that the model reads. (Claude Code blocks only on exit 2; here a hook that crashes
    also blocks, because a broken safety check must not let calls through.)
    PostToolUse: runs after the tool. Exit 2 adds stderr to the result as feedback for the model.
    """

    @wrap_tool_call
    def run_hooks(request, handler):
        call = request.tool_call
        payload = {"tool_name": call["name"], "tool_input": call["args"]}
        for command in _commands(hooks, "PreToolUse", call["name"]):
            stdin = json.dumps({"hook_event_name": "PreToolUse", **payload})
            code, _, stderr = run_process(command, cwd, timeout_s, stdin=stdin)
            if code != 0:
                reason = stderr.strip() or (
                    f"hook timed out after {timeout_s} s" if code is None
                    else f"hook failed with exit {code}"
                )  # fmt: skip
                return ToolMessage(
                    content=f"Blocked by hook: {reason}",
                    tool_call_id=call["id"],
                    name=call["name"],
                    status="error",
                )

        result = handler(request)
        for command in _commands(hooks, "PostToolUse", call["name"]):
            stdin = json.dumps(
                {"hook_event_name": "PostToolUse", **payload, "tool_response": str(result.content)}
            )
            code, _, stderr = run_process(command, cwd, timeout_s, stdin=stdin)
            if code == 2 and stderr.strip():
                result = ToolMessage(
                    content=f"{result.content}\n\nHook feedback: {stderr.strip()}",
                    tool_call_id=result.tool_call_id,
                    name=result.name,
                    status=result.status,
                )
        return result

    return run_hooks
