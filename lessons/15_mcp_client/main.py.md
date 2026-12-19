# `lessons/15_mcp_client/main.py`

## What this file does
It starts the official MCP time server, lists its tools, lets an agent answer a question with them,
and measures the cost of a session.

## Why it exists
It is the shortest path from "MCP is a protocol" to "my agent used a tool from another program".

## How to think about it
An MCP server is a tool library that runs in its own process. Our code is the client: it starts the
process, asks for the tool list, and forwards each tool call. The agent cannot tell an MCP tool from
a Python tool, except that MCP tools are async.

## Block by block

### Block 1: the server list

```python
# One MCP server, started as a child process that talks over stdin and stdout.
SERVERS = {
    "time": {
        "command": "uvx",
        "args": ["mcp-server-time", "--local-timezone=UTC"],
        "transport": "stdio",
    }
}
```

- **What:** a name, the command that starts the server, and the transport.
- **Why `uvx`:** it runs a Python tool from PyPI in its own temporary environment. The server's
  packages do not mix with ours.
- **Why `--local-timezone=UTC`:** the server must know "local". UTC gives the same result on every
  machine.

### Block 2: the cost of a session

```python
async def session_cost(servers: dict, args: dict) -> tuple[float, float]:
    """Seconds for one call of the first tool: with a new session, and with one open session."""
    fresh = (await MultiServerMCPClient(servers).get_tools())[0]
    start = time.perf_counter()
    await fresh.ainvoke(args)
    new_session = time.perf_counter() - start
    async with mcp_tools(servers) as tools:
        ...
```

- **What:** the same call, first through a tool from `get_tools()`, then through a tool from an open
  session.
- **Why `get_tools()` is slow for each call:** its tools open a new session each time they run. With
  `stdio`, a new session is a new process. Measured: 0.74 s against 3.9 ms.
- **Why `servers` and `args` are arguments:** the test runs it on the local echo server, with
  `{"text": "x"}`. No download is needed in CI.

### Block 3: the agent

```python
async with mcp_tools(SERVERS) as tools:
    agent = build_agent(model, tools, system_prompt="Use the time tools. Answer briefly.")
    result = await agent.ainvoke({"messages": [("user", QUESTION)]})
```

- **What:** the same `build_agent` as every lesson, with MCP tools.
- **Why `await agent.ainvoke`:** MCP tools have no sync version. `agent.invoke` would raise
  `NotImplementedError` at the first tool call.
- **Why inside `async with`:** when the block ends, the sessions close and the server processes
  stop. A tool call after that fails.

## Try it

1. Move `agent.ainvoke` outside the `async with` block. Check: the tool call fails with
   `ClosedResourceError` (measured), because the session is closed.
