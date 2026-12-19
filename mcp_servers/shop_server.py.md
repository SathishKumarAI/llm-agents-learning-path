# `mcp_servers/shop_server.py`

## What this file does
It is an MCP server for the sample shop. It offers 2 read-only tools (`list_tables`, `query`), the
handbook pages as resources (`handbook://index`, `handbook://{name}`), and 1 prompt
(`answer_customer`). It runs over `stdio` or over HTTP.

## Why it exists
In lesson 11, the SQL tool worked only inside our Python program. As an MCP server, the same tool
works in any MCP client. Write the tool once; every agent can use it.

## How to think about it
MCP has three kinds of thing a server can offer:

| Kind | Who decides to use it | Example here |
|---|---|---|
| Tool | The model, during a run | `query("SELECT ...")` |
| Resource | The app or the person, by URI | `handbook://returns` |
| Prompt | The person, as a template | `answer_customer(question)` |

A tool is an action. A resource is data to read. A prompt is a ready-made instruction.

## Block by block

### Block 1: the read-only mark

```python
# Tells every MCP client: these tools change nothing, and they touch nothing outside this server.
READ_ONLY = ToolAnnotations(readOnlyHint=True, openWorldHint=False)
```

- **What:** MCP tool annotations. A client reads them with the tool list.
- **Why:** a client can auto-allow read-only tools and ask only for the rest (lesson 09's policy, but
  declared by the server).
- **Limit:** a hint is a claim by the server. The real guard is still `run_query`'s authorizer.

### Block 2: the tools

```python
@server.tool(annotations=READ_ONLY)
def query(sql: str) -> str:
    """Run one read-only SQL SELECT on the shop database. Returns a Markdown table."""
    return run_query(db, sql)
```

- **What:** the same `run_query` as lesson 11. `FastMCP` turns the type hints and the docstring into
  the MCP tool schema.
- **Errors:** a `PermissionError` from `run_query` becomes an MCP error result (`isError: true`).
  A test checks that a `DELETE` comes back as an error with "read-only".

### Block 3: the resources

```python
@server.resource("handbook://{name}", mime_type="text/markdown")
def handbook_page(name: str) -> str:
    """One handbook page, by name (see handbook://index)."""
    if name not in pages:  # an allow list: a name like "../secret" is never a path
        raise ValueError(f"no handbook page {name!r}; see handbook://index")
    return pages[name].read_text(encoding="utf-8")
```

- **What:** a resource **template**: `{name}` is filled from the URI.
- **Why the allow list:** `name` comes from the client. If the code built a path from it
  (`handbook / name`), then `..%2F..%2Fpyproject` could read files outside the handbook. Here the
  name is only a key in a dict of known pages. A test tries 3 names that are not pages.
- **Why `README` is not a page:** `pages` skips it, as in lesson 12.

### Block 4: start

```python
db = args.db or build_shop_db(Path(tempfile.mkdtemp()) / "shop.sqlite")
server = make_server(db, config.HANDBOOK_PATH, port=args.port)
server.run("streamable-http" if args.transport == "http" else "stdio")
```

- **What:** with no `--db`, build a fresh shop in a temp folder each start.
- **Why `config.HANDBOOK_PATH` is from the repo root:** a client can start this server from any
  folder. The first version used `Path("data") / "handbook"`, relative to the current folder, which
  would break outside the repo. Lesson 16 fixed it in `config.py`.
- **Why `streamable-http`:** the current MCP HTTP transport. One endpoint, `/mcp`.

## Try it

1. Start it with `--transport http --port 8765`. In another terminal, connect with
   `{"shop": {"url": "http://127.0.0.1:8765/mcp", "transport": "streamable_http"}}`. Check: the same
   two tools.
