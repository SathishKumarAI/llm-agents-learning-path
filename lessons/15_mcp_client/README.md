# Lesson 15: MCP client

## Goal

At the end of this lesson, you can:

1. Say what MCP is, and why it exists.
2. Start an MCP server, list its tools, and give them to an agent.
3. Keep a session open, and say why that is about 250 times faster.
4. Avoid two traps: MCP tools are async only, and tool names from two servers can clash.

## Concept

Until now, each tool was a Python function inside our program. **MCP** (Model Context Protocol) is
a standard way for a program to offer tools to **any** agent, over a pipe or HTTP. Write a tool once
as an MCP server, and Claude Code, Claude Desktop, Cursor and our own agent can all use it.

```mermaid
sequenceDiagram
  participant A as our agent (MCP client)
  participant S as mcp-server-time (child process)
  A->>S: start the process (uvx mcp-server-time)
  A->>S: initialize, list tools
  S-->>A: get_current_time, convert_time, get_time_ago (name, description, JSON schema)
  Note over A: load_mcp_tools turns each into a LangChain tool
  A->>S: call get_current_time {"timezone": "Asia/Kolkata"}
  S-->>A: {"datetime": "2026-12-20T04:38:01+05:30", ...}
```

| Part | What it is | Here |
|---|---|---|
| Server | A program that offers tools | `mcp-server-time` (official, Python) |
| Transport | How client and server talk | `stdio`: the server is a child process; JSON messages on stdin and stdout |
| Session | One open connection to one server | `client.session("time")` |
| Adapter | MCP tools to LangChain tools | `langchain-mcp-adapters` |

## Code walk

| File | What it does |
|---|---|
| `src/agentkit/mcp.py` | `mcp_tools(connections)`: open a session to each server, keep it open, return the tools |
| `main.py` | Step 1 list the tools, Step 2 an agent uses them, Step 3 the cost of a session |
| `tests/fixtures/echo_server.py` | A tiny MCP server for tests, so CI needs no download |
| `test_main.py`, `tests/test_mcp.py` | Tools load with a prefix, calls work, errors reach the model, open sessions are fast |

## Run it

```bash
uv run python lessons/15_mcp_client/main.py ollama:qwen38-27b
```

Real runs on 2026-12-19 (the first run of `uvx` downloads the server):

```text
--- Step 1: the tools that the server offers ---
  time_get_current_time: Get current time in a specific timezone
  time_convert_time: Convert time between timezones
  time_get_time_ago: Get the time a given number of days, hours, minutes and seconds ago ...
--- Step 2: an agent uses them (MCP tools are async: use ainvoke) ---
  time_get_current_time({'timezone': 'Asia/Kolkata'})
  time_get_current_time({'timezone': 'America/New_York'})
  A: Kolkata: 4:40 AM (Sunday, Dec 20). New York: 6:10 PM (Saturday, Dec 19).
     They are 10.5 hours apart (Kolkata is ahead).
--- Step 3: what a session costs ---
  new session: 0.74 s, open session: 3.9 ms
```

`llama3.1:8b` also got 10.5 hours (14.0 s in total). `qwen38-27b` took 23.7 s.

### Three facts measured while building this lesson

| Fact | Why it matters |
|---|---|
| A sync `tool.invoke(...)` raises `NotImplementedError: StructuredTool does not support sync invocation.` | Run agents with MCP tools with `await agent.ainvoke(...)` |
| A new session for each call: 0.74 to 0.79 s. An open session: 3 to 4 ms | `MultiServerMCPClient.get_tools()` opens a new session (a new process) for each call. Keep sessions open with `mcp_tools` |
| `langchain-mcp-adapters` 0.3.2 needs `mcp>=1.24.0,<2.0.0`, so `uv` installed `mcp` 1.30.0 | The newest MCP spec (2026-07-28) is in `mcp` 2.x, which the adapters cannot use yet. This course uses `mcp` 1.30 |

## What can go wrong

| Problem | Cause | Fix |
|---|---|---|
| `NotImplementedError: StructuredTool does not support sync invocation.` | `agent.invoke` with MCP tools | `await agent.ainvoke(...)` inside `asyncio.run(...)` |
| Each tool call takes almost 1 s | A new session (a new server process) for each call | `async with mcp_tools(...)` |
| Two servers both have a `search` tool | Same name | `mcp_tools` adds the server name: `docs_search`, `web_search` |
| The server does not start | Wrong command, or `uvx` is not on `PATH` | Run the command by hand first, like `uvx mcp-server-time` |
| `uvx` is slow the first time | It downloads the server | Normal; later runs use the cache |

## Exercises

1. Add the official fetch server: `"fetch": {"command": "uvx", "args": ["mcp-server-fetch"], "transport": "stdio"}`.
   Check: the tool list has `fetch_fetch`. (It reads web pages: see the safety rules in step 26.)
2. Ask: "What time was it in Tokyo 3 hours ago?" Check: the agent calls `time_get_time_ago`.
3. Remove `tool_name_prefix=True` in `agentkit/mcp.py`. Check: the test that expects `echo_echo`
   fails. Then put it back.

Next: lesson 16, build your own MCP server for the shop data.
