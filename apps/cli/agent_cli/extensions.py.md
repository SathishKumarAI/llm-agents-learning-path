# `apps/cli/agent_cli/extensions.py`

## What this file does
`load(root)` finds the project's skills (`.agent/skills/`), the enabled plugins (`.agent/plugins/`),
their hooks, and the MCP servers of `.mcp.json` and of the plugins. `open_servers` starts the
servers; `close` stops them and the browser. `Extensions.tools()` and `prompt()` give the agent
what is loaded now.

## Why it exists
Lessons 17 to 22 built each piece as a library: skills, plugins, MCP, hooks, the browser. This file
plugs them into one product, for one project folder, with one place that knows what is on.

## How to think about it
Everything is loaded from files when the app starts, and again on `/plugin enable` or `/browser`.
After each load, the app builds a new agent on the same checkpointer, so the conversation goes on
with the new tools.

| Extension | From | Becomes |
|---|---|---|
| Skill | `.agent/skills/<name>/SKILL.md`, or a plugin's `skills/` | A line in the system prompt, and `load_skill` / `read_skill_file` |
| Hook | A plugin's `hooks/hooks.json` | `hook_middleware` around every tool call |
| MCP server | `.mcp.json`, or a plugin's `.mcp.json` | Its tools, with the server name in front |
| Browser | `/browser on` | `browser_open`, `browser_snapshot`, `browser_click`, `browser_type` |

## Block by block

### Block 1: one broken server is not fatal

```python
try:  # one broken server must not stop the others
    ext.mcp += await stack.enter_async_context(mcp_tools({name: spec}))
except Exception as error:  # a missing command, a crash at start, a bad URL
```

- **What:** each server starts alone. A failed one goes into `ext.failed`, and `/mcp` shows why.

### Block 2: one task owns the sessions

```python
async def open_servers(ext: Extensions) -> None:
    ready, ext.stop = asyncio.Event(), asyncio.Event()
    ext.holder = asyncio.create_task(_hold(ext, ready, ext.stop))
    await ready.wait()
```

- **Found:** the first version opened the sessions in the `/plugin enable` worker and closed them in
  `on_unmount`. anyio raised `RuntimeError: Attempted to exit cancel scope in a different task than
  it was entered in`. MCP sessions use cancel scopes, which must close in the task that opened
  them. Now `_hold` opens them, waits for `stop`, and closes them, all in one task.
- **`finally: ready.set()`:** if `_hold` fails early, `open_servers` must not wait for ever.

### Block 3: plugin commands use this Python

```python
# Plugin commands use ${PYTHON}: this Python has the mcp package (as in lesson 20).
PLUGIN_ENV = {**os.environ, "PYTHON": sys.executable}
```

- **Why:** the lesson 20 plugin starts its server with `${PYTHON}`. The CLI's own Python has the
  `mcp` package installed.

## Try it
1. Add a server with a wrong command to `.mcp.json`. Start `uv run agent` and type `/mcp`.
