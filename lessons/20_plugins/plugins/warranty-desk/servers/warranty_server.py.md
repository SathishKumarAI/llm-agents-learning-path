# `lessons/20_plugins/plugins/warranty-desk/servers/warranty_server.py`

## What this file does
The plugin's MCP server. `years(part)` gives the warranty period (and the battery rule).
`file_claim(order_id, part, photo)` files a claim and returns its number.

## Why it exists
A plugin brings its tools as an MCP server, in its own process (see the lesson README for why).

## Block by block

### Block 1: a read-only tool

```python
@server.tool(annotations=ToolAnnotations(readOnlyHint=True))
def years(part: str) -> str:
    """The warranty for a part, in years. For a battery, also the capacity rule."""
```

- **What:** the same numbers as `data/handbook/warranty.md`, as a tool.
- **Why read-only:** a lookup changes nothing. `file_claim` has no such mark: it creates a claim.

### Block 2: the claim counter

```python
_claims = itertools.count(1001)
```

- **What:** each claim gets the next number, 1001 first.
- **Limit:** the numbers are in memory. A restart starts again at 1001. A real server writes claims
  to a database.

## Try it

1. Call `years("tyres")` through the agent. Check: the error lists the parts that have a warranty.
