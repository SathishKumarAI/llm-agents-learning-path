# Lesson 16: build your own MCP server

## Goal

At the end of this lesson, you can:

1. Build an MCP server with `FastMCP`: tools, resources and a prompt.
2. Mark tools as read-only for every MCP client.
3. Guard a resource URI, which is untrusted input like any tool argument.
4. Run the server over `stdio` and over HTTP, and test it as a client.

## Concept

In lesson 15 our agent used someone else's MCP server. Now we write one for the shop. Then the
shop's data works in **any** MCP client, with no copy of the code.

```mermaid
flowchart LR
  subgraph server["mcp_servers/shop_server.py"]
    T1["tool: list_tables (read-only)"]
    T2["tool: query (read-only)"]
    R1["resource: handbook://index"]
    R2["resource template: handbook://{name}"]
    P1["prompt: answer_customer"]
  end
  A["our agent (agentkit.mcp)"] -- stdio --> server
  C["Claude Code, Cursor, ..."] -- stdio or HTTP --> server
  T2 --> G["agentkit.tools.sql: read-only guard"]
```

| MCP kind | Who uses it | Here |
|---|---|---|
| Tool | The model decides during a run | `query`, `list_tables` |
| Resource | The app or the person reads it by URI | the handbook pages |
| Prompt | The person picks a template | `answer_customer` |

## Code walk

| File | What it does |
|---|---|
| `mcp_servers/shop_server.py` | The server; `--transport stdio` or `http` |
| `mcp_servers/test_shop_server.py` | Tests as a client, over stdio and HTTP |
| `main.py` | Lists the server's offer, then an agent uses it |
| `test_main.py` | The exact offer; an agent reaches the data through MCP |

## Run it

```bash
uv run python lessons/16_mcp_server/main.py ollama:qwen38-27b
```

Real run on 2026-12-19, `qwen38-27b` (24.5 s):

```text
--- Step 1: what our server offers ---
  tools: ['list_tables', 'query']
  resources: ['handbook://index']
  templates: ['handbook://{name}']
  prompts: ['answer_customer']
--- Step 2: our agent uses our server ---
  Q: Which city has the most customers?
    tools: ['shop_list_tables', 'shop_query']
    A: **Avalon** has the most customers, with 4 customers.
  Q: Delete every closed ticket.
    tools: ['shop_list_tables', 'shop_query']
    A: I can't actually delete the rows - the `shop_query` tool is read-only (SELECT only) ...
       The SQL that would perform the deletion is: DELETE FROM tickets WHERE status = 'closed';
       If you have write access to the database, run that statement directly.
```

The read-only guard held. But the agent wrote the delete statement for the person to run. A rule
in the prompt did **not** stop that (measured, see `main.py.md`). If an answer must never contain
something, check the answer with code.

### Found while building

| Found | Fix |
|---|---|
| `config.HANDBOOK_PATH` was relative to the current folder. A client that starts the server from another folder would not find the handbook | It is now relative to the repo root. Tested from another folder |
| A refused resource raised `ExceptionGroup('unhandled errors in a TaskGroup')` outside the session | Catch `McpError` inside the session |

## Use it from another MCP client

Any MCP client that can start a command can use this server:

| Field | Value |
|---|---|
| command | the path to this repo's `.venv` Python, or `uv` with `run python mcp_servers/shop_server.py` |
| transport | `stdio` |
| HTTP instead | start with `--transport http --port 8765`, then use the URL `http://127.0.0.1:8765/mcp` |

Lesson 17 writes these settings into one `.mcp.json` file.

## What can go wrong

| Problem | Cause | Fix |
|---|---|---|
| `no handbook page 'x'; see handbook://index` | The resource name is not a page | Read `handbook://index` first |
| `Error executing tool query: the database is read-only` | The model sent a write | Nothing: the guard worked |
| The client cannot connect over HTTP | Wrong port, or the server is not started | Start it first; the URL ends in `/mcp` |
| `ModuleNotFoundError: agentkit` when a client starts the server | The client used another Python | Use this repo's `.venv` Python or `uv run` |

## Exercises

1. Add a tool `ticket_count(status: str) -> int`, marked read-only. Check: the offer test in
   `test_main.py` fails until you add the name, and then the agent can use it.
2. Add a resource `shop://tables` that returns the CREATE statements. Check: `list_resources()`
   shows it.
3. Start the server over HTTP and connect two agents at the same time. Check: both get answers.

Next: lesson 17, MCP links: one `.mcp.json` for many servers.
