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

### Block 2: PreToolUse

```python
for command in _commands(hooks, "PreToolUse", call["name"]):
    stdin = json.dumps({"hook_event_name": "PreToolUse", **payload})
    code, _, stderr = run_process(command, cwd, timeout_s, stdin=stdin)
    if code != 0:
        reason = stderr.strip() or (
            f"hook timed out after {timeout_s} s" if code is None
            else f"hook failed with exit {code}"
        )  # fmt: skip
        return ToolMessage(
            content=f"Blocked by hook: {reason}",
            tool_call_id=call["id"],
            name=call["name"],
            status="error",
        )
```

- **What:** each matching hook gets the call as JSON. Any exit that is not 0 blocks the call.
- **Why `run_process`:** it is the shell tool's runner (lesson 08), with stdin and the process-tree
  timeout. A hung hook is stopped after `HOOK_TIMEOUT_S`. A test with a 1 s limit takes 1.14 s.
- **Why `name=call["name"]`:** the first version left it out, and the lesson printed `tool None` for
  blocked calls. A test now checks the name.

### Block 3: PostToolUse

```python
result = handler(request)
for command in _commands(hooks, "PostToolUse", call["name"]):
    ...
    if code == 2 and stderr.strip():
        result = ToolMessage(
            content=f"{result.content}\n\nHook feedback: {stderr.strip()}",
            ...
        )
```

- **What:** after the tool, each matching hook sees the result. Exit 2 adds its stderr as feedback.
- **Why only exit 2:** other exits are a hook bug. A bug in a log or format hook must not change what
  the model sees.

## Try it

1. Make a hook config with `"matcher": "write_.*"`. Check: it runs for `write_file`, not `edit_file`.
