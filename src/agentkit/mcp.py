"""MCP client: open one session to each MCP server and give their tools to an agent.

Owns: mcp_tools(), the async context manager that keeps the sessions open.
Does not own: the list of servers (lesson 17 reads it from .mcp.json) or any MCP server.
"""

from collections.abc import AsyncIterator
from contextlib import AsyncExitStack, asynccontextmanager
from typing import Any

from langchain_core.tools import BaseTool
from langchain_mcp_adapters.client import MultiServerMCPClient
from langchain_mcp_adapters.tools import load_mcp_tools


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
