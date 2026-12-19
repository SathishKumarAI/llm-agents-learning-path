# Lesson 17: MCP links

## Goal

At the end of this lesson, you can:

1. Link many MCP servers in one config file, in the format that Claude Code's `.mcp.json` uses.
2. Keep secrets out of the file with `${NAME}` variables.
3. See what a linked server really offers, and keep only the tools your agent needs.
4. Ask one question that needs three servers at once.

## Concept

Lessons 15 and 16 wrote each server's connection in Python. A real agent links many servers, and
the list changes: a new server, a token, a port. That list belongs in a file, not in code.

```json
{
  "mcpServers": {
    "shop":  { "command": "uv",  "args": ["run", "python", "mcp_servers/shop_server.py"] },
    "time":  { "command": "uvx", "args": ["mcp-server-time", "--local-timezone=${TIMEZONE:-UTC}"] },
    "files": { "command": "npx", "args": ["-y", "@modelcontextprotocol/server-filesystem@2.5.0", "data/handbook"] }
  }
}
```

| Entry field | Meaning |
|---|---|
| `command`, `args` | A `stdio` server: our code starts this command as a child process |
| `url` (with `type: "http"`) | An HTTP server that is already running |
| `env`, `headers` | Extra environment for a `stdio` server; HTTP headers (for a token) |
| `${NAME}`, `${NAME:-default}` | Taken from the environment when the file is read |

```mermaid
flowchart LR
  F["mcp.json"] --> L["load_mcp_config"] --> C["connections"] --> M["mcp_tools: open 3 sessions"]
  M --> T["23 tools"] --> K["keep 5 (an allow list)"] --> A((agent))
```

**A linked server brings tools you did not ask for.** The official filesystem server offers 18
tools, and 8 of them change the disk (`write_file`, `append_file`, `edit_file`,
`create_directory`, `move_file`, `copy_file`, `delete_file`, `delete_directory`). The server keeps them inside its folder,
but the agent does not need them. So the lesson keeps an explicit list of 5 tools. And if a tool is
kept by mistake, lesson 09's policy asks before it runs: unknown tools ask by default.

**Secrets stay out of the file, and out of the servers.** A token goes in as `${GITHUB_TOKEN}`,
from the environment. And a `stdio` server does not get our environment: the MCP SDK gives it only a
small safe set (`PATH`, `TEMP`, `USERPROFILE` and a few more), plus the entry's own `env`. Our
`ANTHROPIC_API_KEY` does not reach any server unless the file passes it on purpose.

## Code walk

| File | What it does |
|---|---|
| `mcp.json` | The three linked servers |
| `src/agentkit/mcp.py` | `load_mcp_config` (this lesson) and `mcp_tools` (lesson 15) |
| `main.py` | Step 1 the servers, Step 2 their tools and the allow list, Step 3 one question |
| `test_main.py`, `tests/test_mcp_config.py` | The file parses; variables; bad entries; the shop entry starts |

## Run it

```bash
uv run python lessons/17_mcp_links/main.py ollama:qwen38-27b
```

Real run on 2026-12-19, `qwen38-27b` (22.3 s, with all 3 servers started):

```text
--- Step 1: the servers in mcp.json ---
  shop: uv run python mcp_servers/shop_server.py
  time: uvx mcp-server-time --local-timezone=UTC
  files: npx -y @modelcontextprotocol/server-filesystem@2.5.0 data/handbook
--- Step 2: what the servers offer ---
  {'shop': 2, 'time': 3, 'files': 18} = 23 tools
  dropped 18, for example ['files_delete_directory', 'files_delete_file', 'files_edit_file', 'files_move_file']
  if kept, the policy would say: ask
--- Step 3: one question, three servers ---
  tools used: ['shop_list_tables', 'files_list_directory', 'time_get_current_time', 'shop_query', 'files_list_directory']
  A (shortened): 1. Avalon, with 4 customers (Brightwater and Cedar Falls each have 2).
     2. ebike-battery.md, README.md, repairs.md, returns.md, shipping.md, warranty.md
     3. 2026-12-19 23:22:49 UTC (Saturday)
```

All three answers are right, from three servers written in two languages (Python and Node).

### Use the same file with Claude Code

The file uses Claude Code's `.mcp.json` format (`mcpServers`, `command`, `args`, `env`, `type`,
`url`, `headers`, `${NAME}` and `${NAME:-default}`). To use these servers in Claude Code, copy the
file to `.mcp.json` at the root of the project. Claude Code asks you to approve a project's servers
before it starts them. This repo keeps the file in the lesson folder, so that opening the repo
starts nothing by surprise.

## What can go wrong

| Problem | Cause | Fix |
|---|---|---|
| `KeyError: environment variable TOKEN is not set (server 'gh')` | `${TOKEN}` with no value and no default | Set it in `.env` or the shell. The error never shows a value |
| `ValueError: server 'x' needs a command or a url` | An entry with neither | Add one |
| A server works in your terminal but not here | It runs with a small environment, in the config's folder (or `cwd`) | Pass what it needs in `env`; check the paths |
| `Parent directory does not exist` from the filesystem server | It reads a relative path from inside its own folder | Use a path inside `data/handbook`, like `returns.md` |
| An `npx` server changes after an update | No version in `args` | Pin it: `@modelcontextprotocol/server-filesystem@2.5.0` |

## Exercises

1. Run with `TIMEZONE=Asia/Kolkata`. Check: Step 1 shows `--local-timezone=Asia/Kolkata`.
2. Add `"files_write_file"` to `KEEP` and ask the agent to write a note into the handbook folder.
   Check: write the question so you can see if the policy would ask, and why the allow list is
   still the better guard.
3. Start the shop server over HTTP (lesson 16) and change its entry to
   `{"type": "http", "url": "http://127.0.0.1:8765/mcp"}`. Check: the same answer.

Next: lesson 18, skills: instructions that load only when they are needed.
