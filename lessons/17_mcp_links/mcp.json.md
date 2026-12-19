# `lessons/17_mcp_links/mcp.json`

## What this file does
It lists the three MCP servers that lesson 17 links: the shop (ours, Python), the time server
(official, Python, through `uvx`), and the filesystem server (official, Node, through `npx`).

## Why it exists
The list of servers is configuration, not code. It changes more often than the code, and other
tools (Claude Code) can read the same file.

## How to think about it
Each entry answers one question: "how do I start or reach this server?" A `command` is for a server
that our code starts. A `url` is for a server that is already running.

## Block by block

### Block 1: our server

```json
"shop": {
  "command": "uv",
  "args": ["run", "python", "mcp_servers/shop_server.py"]
}
```

- **What:** `uv run` starts the server with this repo's Python and packages.
- **Why the path is from the repo root:** `main.py` passes `cwd=ROOT`. Claude Code also starts
  servers from the project root.

### Block 2: a variable with a default

```json
"args": ["mcp-server-time", "--local-timezone=${TIMEZONE:-UTC}"]
```

- **What:** `${TIMEZONE:-UTC}` is the value of `TIMEZONE`, or `UTC` if it is not set.
- **Why:** each person can choose their own time zone without editing the file.

### Block 3: a pinned Node server

```json
"args": ["-y", "@modelcontextprotocol/server-filesystem@2.5.0", "data/handbook"]
```

- **What:** `-y` lets `npx` download with no question. `@2.5.0` pins the version. `data/handbook` is
  the only folder that the server may use.
- **Why pin the version:** with no version, `npx` takes the newest each time. A new version can add
  tools or change their names, and the agent's allow list would silently go stale.

## Try it

1. Add an entry `"broken": {"args": ["x"]}`. Run `main.py`. Check: `ValueError: server 'broken'
   needs a command or a url`. Then remove it.
