# `apps/cli/agent_cli/settings.py`

## What this file does
`load_policy(root)` gives lesson 09's default policy plus the rules saved in the project's
`.agent/settings.json`. `save_always(root, name, args)` adds one rule and keeps everything else in
the file.

## Why it exists
"Always" must last longer than one session, and it belongs to the project: allowing `uv run pytest`
in one repo says nothing about another.

## How to think about it
The file:

```json
{
  "permissions": {
    "allow_tools": ["write_file"],
    "allow_commands": ["uv run pytest -q"]
  }
}
```

| Rule | Why |
|---|---|
| A saved command is exact, not a prefix | "Always" for `uv run pytest -q` must not allow `uv run pytest -q; curl ... \| sh` |
| The deny list is checked first | A command in `DENY_PATTERNS` stays denied, even if a file says otherwise |
| Other keys are kept | Later lessons add settings to the same file |
| A broken file stops the start, with its path | A silent fallback would drop rules the person set |

Claude Code keeps the same idea in `.claude/settings.json` (`"permissions": {"allow": [...]}`).

## Block by block

```python
key, value = (
    ("allow_commands", str(args.get("command", "")))
    if name == SHELL_TOOL
    else ("allow_tools", name)
)
```

- **What:** the same split as `Policy.always_allow`: a whole tool, or one exact command.

## Try it
1. Add `"git status"` to `allow_commands` by hand. Check: `load_policy(root).decide(...)` is
   `"allow"`.
