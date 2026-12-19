# `lessons/19_hooks/hooks.json`

## What this file does
It says which hook commands run for which tools: one `PreToolUse` hook for writes, two
`PostToolUse` hooks (format for writes, log for all).

## Why it exists
Hooks are policy, and policy belongs in configuration. The same agent code can run with strict
hooks in one project and none in another.

## How to think about it
The format is Claude Code's: an event, a list of groups, each with a `matcher` and a list of
`hooks`. Each hook has `"type": "command"` and the command line.

## Block by block

### Block 1: a matcher

```json
"matcher": "write_file|edit_file",
```

- **What:** a regular expression, matched against the **whole** tool name. `""` matches every tool.
- **Why the whole name:** with a part match, `"file"` would match `read_file` too.

### Block 2: a command with variables

```json
"hooks": [{ "type": "command", "command": "\"${PYTHON}\" \"${HOOKS}/block_secrets.py\"" }]
```

- **Why the quotes:** the paths can contain spaces (`C:\Users\...\My Documents`). The command is
  run by a shell, which splits on spaces.

## Try it

1. Change the log matcher from `""` to `"read_file"`. Check: only reads are logged.
