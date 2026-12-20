"""Project settings in .agent/settings.json: the allow rules that the person saved with "always".

Owns: load_policy() (default rules + saved rules) and save_always() (add one rule, keep the rest).
Does not own: what a rule means (agentkit.permissions.Policy) or the settings path (config).
"""

import json
from pathlib import Path
from typing import Any

from agentkit import config
from agentkit.permissions import SHELL_TOOL, Policy, default_policy


def _read(path: Path) -> dict[str, Any]:
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise ValueError(f"{path}: not valid JSON ({error})") from None
    if not isinstance(data, dict):
        raise ValueError(f"{path}: must hold a JSON object")
    return data


def load_policy(root: Path) -> Policy:
    policy = default_policy()
    saved = _read(root / config.CLI_SETTINGS_PATH).get("permissions", {})
    policy.allow_tools |= set(saved.get("allow_tools", []))
    policy.allowed_commands |= set(saved.get("allow_commands", []))
    return policy


def save_always(root: Path, name: str, args: dict[str, Any]) -> None:
    """Save one "always" answer. For the shell, only that exact command (as Policy.always_allow)."""
    path = root / config.CLI_SETTINGS_PATH
    data = _read(path)
    permissions = data.setdefault("permissions", {})
    key, value = (
        ("allow_commands", str(args.get("command", "")))
        if name == SHELL_TOOL
        else ("allow_tools", name)
    )
    rules = permissions.setdefault(key, [])
    if value not in rules:
        rules.append(value)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
