"""Expand ${NAME} and ${NAME:-default} in config values, from the environment.

Owns: expand_variables(), used by the .mcp.json loader (mcp.py) and the hooks loader (hooks.py).
Does not own: where the environment comes from (the caller passes it).
"""

import re
from collections.abc import Mapping
from typing import Any

# ${NAME} or ${NAME:-default}, as in Claude Code's config files.
_VARIABLE = re.compile(r"\$\{([A-Za-z_][A-Za-z0-9_]*)(?::-([^}]*))?\}")


def expand_variables(value: Any, env: Mapping[str, str], where: str) -> Any:
    """Replace ${NAME} in every string of value. A missing name raises; its value never prints."""
    if isinstance(value, str):

        def replace(match: re.Match) -> str:
            name, default = match.group(1), match.group(2)
            if name in env:
                return env[name]
            if default is not None:
                return default
            raise KeyError(f"environment variable {name} is not set ({where})")

        return _VARIABLE.sub(replace, value)
    if isinstance(value, list):
        return [expand_variables(v, env, where) for v in value]
    if isinstance(value, dict):
        return {k: expand_variables(v, env, where) for k, v in value.items()}
    return value
