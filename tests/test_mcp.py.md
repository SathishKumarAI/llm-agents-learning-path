# `tests/test_mcp.py`

## What this file does
It starts the test echo server and checks the MCP client: the tool names, a call, the speed of an
open session, an agent with `ainvoke`, a server error, and a server that does not start.

## Why it exists
MCP has many moving parts: a process, a pipe, a protocol, an adapter. These tests run the real
parts, with a server that needs no network, so a break in any part shows up in CI.

## Block by block

### Block 1: speed as a test

```python
async def timed():
    async with mcp_tools(CONNECTIONS) as tools:
        echo = next(t for t in tools if t.name == "echo_echo")
        await echo.ainvoke({"text": "warm"})
        start = time.perf_counter()
        for _ in range(5):
            await echo.ainvoke({"text": "x"})
        return (time.perf_counter() - start) / 5

# A new session for each call starts a process: about 0.8 s measured. An open one: ms.
assert run(timed()) < 0.2
```

- **What:** the average of 5 calls on one open session must be under 0.2 s.
- **Why:** if someone changes `mcp_tools` back to `get_tools()`, each call takes about 0.8 s, and
  this test fails.

### Block 2: errors reach the model

```python
agent = build_agent(fake_model(tool_call("echo_fail", {"reason": "boom"}), "ok"), tools)
result = await agent.ainvoke({"messages": [("user", "go")]})
```

- **What:** the server's `fail` tool raises `ValueError("boom")` in the server process. The model's
  tool result contains "boom".

### Block 3: a broken server

```python
with pytest.raises(Exception):  # noqa: B017 - the adapters raise different types by OS
    run(open_it())
```

- **Why the broad `Exception`:** the error type depends on how the child process dies, and that
  differs between Windows and Linux. The test proves that it fails loudly, not how.

## Try it

1. Replace `mcp_tools` in the speed test with `MultiServerMCPClient(CONNECTIONS).get_tools()`.
   Check: the test fails.
