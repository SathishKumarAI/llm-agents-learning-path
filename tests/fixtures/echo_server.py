"""A tiny MCP server for tests: two tools, no network. Run over stdio by tests/test_mcp.py.

Owns: the test server's tools.
Does not own: the course's real MCP server (lesson 16, mcp_servers/).
"""

from mcp.server.fastmcp import FastMCP

server = FastMCP("echo")


@server.tool()
def echo(text: str) -> str:
    """Return the text unchanged."""
    return text


@server.tool()
def fail(reason: str) -> str:
    """Always raise an error with the reason."""
    raise ValueError(reason)


if __name__ == "__main__":
    server.run("stdio")
