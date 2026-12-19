# `mcp_servers/test_shop_server.py`

## What this file does
It starts the shop server and tests it as an MCP client would: the tools and their read-only mark,
a query, a refused delete, the resources, 3 refused resource names, the prompt, and the HTTP
transport.

## Why it exists
A server is used by clients we do not control. The only way to know what they see is to be a
client: start the process, speak MCP, read the replies.

## Block by block

### Block 1: one session for each test

```python
def with_session(connections: dict, work):
    async def go():
        async with MultiServerMCPClient(connections).session("shop") as session:  # type: ignore[arg-type]
            return await work(session)

    return asyncio.run(go())
```

- **What:** opens a raw MCP session (not LangChain tools), so a test can read resources and prompts.

### Block 2: errors inside the session

```python
async def work(s):
    # Catch inside the session: outside, the session's task group wraps it in an ExceptionGroup.
    try:
        await s.read_resource(f"handbook://{name}")
    except McpError as error:
        return str(error)
    return "read"
```

- **Why catch here:** the first version used `pytest.raises(...)` outside the session. It failed:
  the error came out as `ExceptionGroup('unhandled errors in a TaskGroup')`, with the real message
  inside. Inside the session, the error is a plain `McpError`.

### Block 3: HTTP

```python
process = subprocess.Popen(
    [sys.executable, str(SERVER), "--transport", "http", "--port", str(port)],
    ...
)
try:
    ...
    for _ in range(100):  # wait up to 10 s for the server to listen
```

- **Why a free port:** a fixed port (8765) could be in use by another program. The OS gives a free one.
- **Why wait in a loop:** the server needs a moment to start. A fixed `sleep(3)` is too long on a fast
  machine and too short on a slow one.
- **Why `finally`:** the server process must stop even if the test fails.

## Try it

1. Remove the `if name not in pages` check in `shop_server.py` and build the path from `name`.
   Check: the `..%2F..%2Fpyproject` case no longer says "no handbook page".
