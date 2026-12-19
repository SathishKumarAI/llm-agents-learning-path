# `src/agentkit/mcp.py`

## What this file does
`load_mcp_config(path)` reads a `.mcp.json` file (lesson 17) and returns connections.
`mcp_tools(connections)` is an async context manager. It opens one session to each MCP server,
loads each server's tools with the server name in front, and keeps the sessions open until the
`async with` block ends.

## Why it exists
`MultiServerMCPClient.get_tools()` returns tools that open a **new** session on each call. For a
`stdio` server, that starts a new process each time: 0.74 to 0.79 s for each call (measured). The
CLI makes many tool calls in one session. It needs open sessions.

## How to think about it
A session is a resource, like an open file. Open it once, use it many times, close it once.
`async with` is how Python says "open, use, close", even if an error happens in the middle.

## Block by block

### Block 0: read the config file (lesson 17)

```python
# ${NAME} or ${NAME:-default}, as in Claude Code's .mcp.json.
_VARIABLE = re.compile(r"\$\{([A-Za-z_][A-Za-z0-9_]*)(?::-([^}]*))?\}")
```

- **What:** finds `${NAME}` and `${NAME:-default}` in any string of the file.
- **Why expand every string (`_expand` walks lists and dicts):** a token can be in `args`, `env` or
  `headers`. One rule for all.
- **Why a missing name raises, with no value:** a server with an empty token fails later with a
  confusing error. A clear `KeyError` that names the variable and the server is better. The value of
  any variable never appears in an error.

```python
elif "command" in spec:
    connections[name] = {
        "transport": "stdio",
        "command": spec["command"],
        "args": spec.get("args", []),
        # The MCP SDK adds only a safe set (PATH, TEMP, ...): our API keys do not leak.
        "env": spec.get("env", {}),
        "cwd": str(cwd or path.parent),
    }
```

- **Why `cwd` is the config file's folder by default:** relative paths in the file then mean "from
  where the file is", as in Claude Code's project `.mcp.json`.
- **The environment:** the MCP SDK starts a `stdio` server with a safe set of variables (on Windows:
  `PATH`, `PATHEXT`, `TEMP`, `USERPROFILE`, `APPDATA` and a few more) plus this `env`. Our API keys
  are not in that set (read in the SDK's `stdio_client`).

### Block 1: open every server

```python
client = MultiServerMCPClient(connections)  # type: ignore[arg-type]
async with AsyncExitStack() as stack:
    tools: list[BaseTool] = []
    for name in connections:
        session = await stack.enter_async_context(client.session(name))
        tools += await load_mcp_tools(session, server_name=name, tool_name_prefix=True)
    yield tools
```

- **What:** for each server, open a session and load its tools. `AsyncExitStack` remembers each open
  session and closes all of them at the end, in reverse order.
- **Why `AsyncExitStack`:** the number of servers comes from a config file (lesson 17). A fixed
  number of nested `async with` lines cannot handle that.
- **Why `tool_name_prefix=True`:** two servers can both have a tool named `search`. With the prefix
  they are `docs_search` and `web_search`. A test checks `echo_echo`.
- **Why the `type: ignore`:** the adapter's type wants its own connection classes. A plain dict (as
  in `.mcp.json`) works at run time. The ignore says so on purpose.

### Block 2: errors

- A tool that raises on the server comes back as an error result (the adapter's
  `handle_tool_errors=True`). A test checks that the model sees the error text.
- A server that does not start raises when the block opens. A test checks it.

## Try it

1. Open `mcp_tools` with two copies of the echo server, named `a` and `b`. Check: the tool names
   are `a_echo`, `a_fail`, `b_echo` and `b_fail`.
