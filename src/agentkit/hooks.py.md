# `src/agentkit/hooks.py`

## What this file does
`load_hooks(path)` reads a hooks JSON file (Claude Code's format). `hook_middleware(hooks, cwd)`
is middleware that runs the matching hook commands before and after each tool call.

## Why it exists
The CLI and plugins (lesson 20) let a person add checks without changing the agent's code. Hooks
are that mechanism: commands in a file.

## How to think about it
A hook is a filter around a tool call. `PreToolUse` can stop the call. `PostToolUse` can add a note
to the result. Each hook is a separate process: it cannot crash the agent, and it can be written in
any language.

## Block by block

### Block 1: which commands match

```python
def _commands(hooks: dict[str, Any], event: str, tool_name: str) -> list[str]:
    """The commands for this event whose matcher (a regular expression) matches the tool name."""
    commands = []
    for group in hooks.get(event, []):
        if re.fullmatch(group.get("matcher") or ".*", tool_name):
            commands += [h["command"] for h in group.get("hooks", []) if h.get("type") == "command"]
    return commands
```

- **Why `fullmatch`:** `"file"` must not match `read_file`. The whole name must fit the pattern.
- **Why `or ".*"`:** an empty matcher means "every tool", as in Claude Code.

### Block 2: one class, a sync and an async path

```python
def wrap_tool_call(self, request: Any, handler: Any) -> Any:
    return self._before(request.tool_call) or self._after(request.tool_call, handler(request))

async def awrap_tool_call(self, request: Any, handler: Any) -> Any:
    # Async agents (all MCP agents) come here. The hook processes run in a worker thread,
    # so the event loop is not blocked while a hook runs.
    blocked = await asyncio.to_thread(self._before, request.tool_call)
    if blocked:
        return blocked
    result = await handler(request)
    return await asyncio.to_thread(self._after, request.tool_call, result)
```

- **What:** `invoke` uses `wrap_tool_call`; `ainvoke` uses `awrap_tool_call`. Both run the same
  `_before` (PreToolUse) and `_after` (PostToolUse).
- **Why a class:** the first version was a sync function with `@wrap_tool_call`. In lesson 20, an MCP
  agent (async) failed on every tool call with "Asynchronous implementation of awrap_tool_call is not
  available". A test with `ainvoke` failed first, then passed.
- **Why `asyncio.to_thread`:** `run_process` waits for a child process. In the event loop, that wait
  would stop every other task. In a thread, it does not.

### Block 3: PreToolUse

```python
for command in _commands(self.hooks, "PreToolUse", call["name"]):
    code, _, stderr = run_process(command, self.cwd, self.timeout_s, stdin=json.dumps(payload))
    if code != 0:
```

- **What:** each matching hook gets the call as JSON. Any exit that is not 0 blocks the call, and the
  block message has the tool's name (the first version left it out and printed `tool None`).
- **Why `run_process`:** the shell tool's runner (lesson 08), with stdin and the process-tree timeout.

### Block 4: PostToolUse

- **What:** after the tool, each matching hook sees the result. Exit 2 adds its stderr as feedback.
  Other exits are a hook bug, and a bug in a log or format hook must not change what the model sees.

## Try it

1. Make a hook config with `"matcher": "write_.*"`. Check: it runs for `write_file`, not `edit_file`.
