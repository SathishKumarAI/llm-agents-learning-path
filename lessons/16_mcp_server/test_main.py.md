# `lessons/16_mcp_server/test_main.py`

## What this file does
It checks the full offer of the server (tools, resources, templates, prompts), and that an agent
can reach the shop data through MCP.

## Why it exists
The README lists what the server offers. If someone adds a tool and forgets the docs, this test
fails, and the list in the README stays true.

## Block by block

### Block 1: the whole offer

```python
assert offer == {
    "tools": ["list_tables", "query"],
    "resources": ["handbook://index"],
    "templates": ["handbook://{name}"],
    "prompts": ["answer_customer"],
}
```

- **What:** an exact match, not "contains". A new tool must be added here on purpose.

### Block 2: the agent path

```python
agent = build_agent(fake_model(tool_call("shop_query", {"sql": sql}), "Avalon."), tools)
```

- **What:** a scripted model calls `shop_query` (the client adds the `shop_` prefix). The real
  server runs the real SQL. The tool result has "Avalon".

## Try it

1. Add a tool to the server. Run this file. Check: the offer test fails until you add the name.
