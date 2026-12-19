# MCP servers

MCP servers that this course builds. Any MCP client can start them: our agent (`agentkit.mcp`),
Claude Code, Claude Desktop, Cursor.

## Change to file

| Change | File |
|---|---|
| The shop server's tools, resources and prompt; how it starts | `shop_server.py` |
| Tests for the shop server (stdio and HTTP) | `test_shop_server.py` |
| The read-only SQL rules that the server uses | `../src/agentkit/tools/sql.py` |

## Start a server

```bash
uv run python mcp_servers/shop_server.py                          # stdio: a client starts it
uv run python mcp_servers/shop_server.py --transport http --port 8765   # HTTP: http://127.0.0.1:8765/mcp
```

## Rules for a server here

| Rule | Why |
|---|---|
| Mark tools that change nothing with `ToolAnnotations(readOnlyHint=True)` | A client can then skip the permission prompt for them |
| Treat a resource URI as untrusted input | `handbook://../../secret` must not become a path. Use an allow list of names |
| Find files from the repo root, not the current folder | A client can start the server from any folder |
| Reuse `agentkit` guards; do not write a second copy | One SQL guard, tested once |
