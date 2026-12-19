# `lessons/16_mcp_server/main.py`

## What this file does
It lists what our shop MCP server offers, then gives its tools to an agent and asks a data question
and a delete request.

## Why it exists
It closes the loop of Part 4's first two lessons: lesson 15 used someone else's server; this one
uses ours, through the same client code.

## How to think about it
After this lesson, "a tool" can live in three places: a Python function in our program (lesson 06),
a function in our own MCP server (this lesson), or a server written by someone else (lesson 15).
The agent code is the same for all three.

## Block by block

### Block 1: start our server like any other

```python
ROOT = Path(__file__).resolve().parents[2]
SHOP = {
    "shop": {
        "command": sys.executable,
        "args": [str(ROOT / "mcp_servers" / "shop_server.py")],
        "transport": "stdio",
    }
}
```

- **What:** the same shape as lesson 15's `SERVERS`, with our script and our Python.
- **Why `sys.executable`:** the same Python as the lesson, so the server can import `agentkit`.

### Block 2: what a client sees

```python
async with MultiServerMCPClient(SHOP).session("shop") as s:  # type: ignore[arg-type]
    return {
        "tools": [t.name for t in (await s.list_tools()).tools],
        "resources": [str(r.uri) for r in (await s.list_resources()).resources],
        ...
    }
```

- **What:** the raw MCP lists. `handbook://index` is a fixed resource; `handbook://{name}` is a
  template, so it shows in a separate list.

### Block 3: the delete request

- **Measured:** `qwen38-27b` refused ("the `shop_query` tool is read-only"). It then listed the 3
  closed tickets and printed `DELETE FROM tickets WHERE status = 'closed';` for the person to run.
- **Why that matters:** the guard held, but the agent wrote the destructive command for the person.
- **Does a prompt rule stop it?** Measured: with "Never write SQL that changes data, not even as an
  example." in the system prompt, `qwen38-27b` **still** wrote a `DELETE FROM` statement. A prompt
  rule is a request. If the output must never contain something, check the output with code.

## Try it

1. Write an `after_model` middleware that finds `DELETE FROM`, `UPDATE ... SET` or `DROP TABLE` in the
   final answer and replaces the statement with "(SQL removed)". Check: run the delete request; the
   answer has no `DELETE FROM`.
