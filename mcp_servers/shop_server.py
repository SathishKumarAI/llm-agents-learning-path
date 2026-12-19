"""An MCP server for the sample shop: read-only SQL tools, the handbook as resources, one prompt.

Owns: the server's tools, resources and prompt, and how to start it (stdio or HTTP).
Does not own: the read-only SQL guard (agentkit.tools.sql) or the shop data (agentkit.sample_data).

Run:  uv run python mcp_servers/shop_server.py                         (stdio, for a client)
      uv run python mcp_servers/shop_server.py --transport http --port 8765
"""

import argparse
import sys
import tempfile
from pathlib import Path

from mcp.server.fastmcp import FastMCP
from mcp.types import ToolAnnotations

from agentkit import config
from agentkit.sample_data import build_shop_db
from agentkit.tools.sql import connect_read_only, run_query

# Tells every MCP client: these tools change nothing, and they touch nothing outside this server.
READ_ONLY = ToolAnnotations(readOnlyHint=True, openWorldHint=False)


def make_server(db: Path, handbook: Path, port: int = 8765) -> FastMCP:
    server = FastMCP(
        "shop",
        instructions="Brightwater Bikes data. Call list_tables before query. Data is read-only.",
        port=port,
    )
    pages = {p.stem: p for p in sorted(handbook.glob("*.md")) if p.name != "README.md"}

    @server.tool(annotations=READ_ONLY)
    def list_tables() -> str:
        """Show the CREATE TABLE statement of each table, so you know the columns."""
        sql = "SELECT sql FROM sqlite_master WHERE type = 'table' ORDER BY name"
        conn = connect_read_only(db)
        try:
            return "\n".join(row[0] for row in conn.execute(sql))
        finally:
            conn.close()

    @server.tool(annotations=READ_ONLY)
    def query(sql: str) -> str:
        """Run one read-only SQL SELECT on the shop database. Returns a Markdown table."""
        return run_query(db, sql)

    @server.resource("handbook://index", mime_type="text/plain")
    def handbook_index() -> str:
        """The names of the handbook pages. Read one with handbook://<name>."""
        return "\n".join(pages)

    @server.resource("handbook://{name}", mime_type="text/markdown")
    def handbook_page(name: str) -> str:
        """One handbook page, by name (see handbook://index)."""
        if name not in pages:  # an allow list: a name like "../secret" is never a path
            raise ValueError(f"no handbook page {name!r}; see handbook://index")
        return pages[name].read_text(encoding="utf-8")

    @server.prompt()
    def answer_customer(question: str) -> str:
        """A prompt for a support answer that uses the shop data and cites its source."""
        return (
            "You answer for Brightwater Bikes. Use the shop tools for numbers and the handbook "
            "resources for policies. Cite the table or the page you used.\n\n"
            f"Customer question: {question}"
        )

    return server


def main(argv: list[str]) -> None:
    parser = argparse.ArgumentParser(description="MCP server for the sample shop.")
    parser.add_argument("--transport", choices=["stdio", "http"], default="stdio")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--db", type=Path, help="a shop SQLite file; default: build a new one")
    args = parser.parse_args(argv)

    db = args.db or build_shop_db(Path(tempfile.mkdtemp()) / "shop.sqlite")
    server = make_server(db, config.HANDBOOK_PATH, port=args.port)
    server.run("streamable-http" if args.transport == "http" else "stdio")


if __name__ == "__main__":
    main(sys.argv[1:])
