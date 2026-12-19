# `src/agentkit/expand.py`

## What this file does
`expand_variables(value, env, where)` replaces `${NAME}` and `${NAME:-default}` in every string of a
config value (strings, lists and dicts, at any depth).

## Why it exists
Two config files use variables: `.mcp.json` (lesson 17) and `hooks.json` (lesson 19). The code was
first written in `mcp.py`; lesson 19 moved it here so that both loaders use one copy.

## How to think about it
A config file must not hold secrets or machine paths. Variables let the file say "the token" or
"this Python", and the environment says which one.

## Block by block

### Block 1: the pattern

```python
# ${NAME} or ${NAME:-default}, as in Claude Code's config files.
_VARIABLE = re.compile(r"\$\{([A-Za-z_][A-Za-z0-9_]*)(?::-([^}]*))?\}")
```

- **What:** `${` then a name, then an optional `:-default`, then `}`.

### Block 2: a missing name

```python
raise KeyError(f"environment variable {name} is not set ({where})")
```

- **What:** the error names the variable and where it is (`server 'gh'`, `hooks in hooks.json`).
- **Why the value is never in an error:** the values are often tokens. An error message ends up in
  logs and in the terminal.

## Try it

1. Call `expand_variables({"a": ["${X:-1}"]}, {}, "test")`. Check: `{"a": ["1"]}`.
