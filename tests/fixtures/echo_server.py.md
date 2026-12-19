# `tests/fixtures/echo_server.py`

## What this file does
It is a tiny MCP server with two tools: `echo` returns its text, and `fail` always raises an error.
Tests start it as a child process over `stdio`.

## Why it exists
Tests of an MCP client need a real MCP server. A server from the internet needs a download and can
change. This one is 20 lines, in the repo, and the same every time.

## How to think about it
`FastMCP` turns a Python function into an MCP tool in the same way that `@tool` turns it into a
LangChain tool: the name, the type hints and the docstring become the schema. Lesson 16 builds a
real server the same way.

## Block by block

### Block 1: the server and its tools

```python
server = FastMCP("echo")


@server.tool()
def echo(text: str) -> str:
    """Return the text unchanged."""
    return text
```

- **What:** a server named `echo` with one tool named `echo`. The client sees it as `echo_echo`.

### Block 2: run

```python
if __name__ == "__main__":
    server.run("stdio")
```

- **What:** read MCP messages from stdin and write answers to stdout until stdin closes.
- **Why `if __name__ == "__main__"`:** pytest must not start the server when it imports files.

## Try it

1. Run `uv run python tests/fixtures/echo_server.py` in a terminal. Check: it waits for input (it
   is a server). Stop it with Ctrl+C.
