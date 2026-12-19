"""MCP client: read a .mcp.json file, open one session to each server, give their tools to an agent.

Owns: load_mcp_config() (the Claude Code .mcp.json format) and mcp_tools() (open sessions).
Does not own: any MCP server (mcp_servers/) or which tools an agent may call (permissions.py).
"""

import json
import os
import re
from collections.abc import AsyncIterator, Mapping
from contextlib import AsyncExitStack, asynccontextmanager
from pathlib import Path
from typing import Any

from langchain_core.tools import BaseTool
from langchain_mcp_adapters.client import MultiServerMCPClient
from langchain_mcp_adapters.tools import load_mcp_tools

# ${NAME} or ${NAME:-default}, as in Claude Code's .mcp.json.
_VARIABLE = re.compile(r"\$\{([A-Za-z_][A-Za-z0-9_]*)(?::-([^}]*))?\}")
_HTTP_TYPES = {None, "http", "streamable-http"}


def _expand(value: Any, env: Mapping[str, str], server: str) -> Any:
    """Replace ${NAME} in every string of value. A missing name raises; its value never prints."""
    if isinstance(value, str):

        def replace(match: re.Match) -> str:
            name, default = match.group(1), match.group(2)
            if name in env:
                return env[name]
            if default is not None:
                return default
            raise KeyError(f"environment variable {name} is not set (server {server!r})")

        return _VARIABLE.sub(replace, value)
    if isinstance(value, list):
        return [_expand(v, env, server) for v in value]
    if isinstance(value, dict):
        return {k: _expand(v, env, server) for k, v in value.items()}
    return value


def load_mcp_config(
    path: Path, env: Mapping[str, str] | None = None, cwd: Path | None = None
) -> dict[str, dict[str, Any]]:
    """Read {"mcpServers": {...}} and return connections for mcp_tools().

    A server with "command" runs over stdio, in `cwd` (default: the folder of the file). A server
    with "url" uses streamable HTTP. ${NAME} in any string comes from `env` (default: os.environ).
    """
    env = os.environ if env is None else env
    servers = json.loads(path.read_text(encoding="utf-8"))["mcpServers"]
    connections: dict[str, dict[str, Any]] = {}
    for name, raw in servers.items():
        spec = _expand(raw, env, name)
        kind = spec.get("type")
        if "url" in spec:
            if kind not in _HTTP_TYPES:
                raise ValueError(f"server {name!r}: type {kind!r} is not supported; use http")
            connections[name] = {
                "transport": "streamable_http",
                "url": spec["url"],
                "headers": spec.get("headers", {}),
            }
        elif "command" in spec:
            connections[name] = {
                "transport": "stdio",
                "command": spec["command"],
                "args": spec.get("args", []),
                # The MCP SDK adds only a safe set (PATH, TEMP, ...): our API keys do not leak.
                "env": spec.get("env", {}),
                "cwd": str(cwd or path.parent),
            }
        else:
            raise ValueError(f"server {name!r} needs a command or a url")
    return connections


@asynccontextmanager
async def mcp_tools(connections: dict[str, dict[str, Any]]) -> AsyncIterator[list[BaseTool]]:
    """Yield the tools of every server. Tool names get the server name in front: echo_echo.

    The sessions stay open until the `async with` block ends. Measured: a new session for each
    call costs about 0.8 s (it starts the server process); an open session costs about 3 ms.
    """
    client = MultiServerMCPClient(connections)  # type: ignore[arg-type]
    async with AsyncExitStack() as stack:
        tools: list[BaseTool] = []
        for name in connections:
            session = await stack.enter_async_context(client.session(name))
            tools += await load_mcp_tools(session, server_name=name, tool_name_prefix=True)
        yield tools
