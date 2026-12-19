# `tests/test_hooks.py`

## What this file does
It tests `hook_middleware` with hook scripts written into a temp folder: allow, block with a reason,
the JSON payload, a crash, a timeout, a matcher that does not match, PostToolUse feedback, and
`load_hooks` with a variable.

## Why it exists
Each exit code has a different meaning. One test for each meaning keeps the rules exact.

## Block by block

### Block 1: a hook in two lines

```python
def script(folder: Path, name: str, body: str) -> str:
    """Write a hook script and return the command that runs it."""
    path = folder / name
    path.write_text("import json, sys\npayload = json.load(sys.stdin)\n" + body, encoding="utf-8")
    return f'"{sys.executable}" "{path}"'
```

- **What:** every test hook reads the payload, then runs its own `body`.

### Block 2: fail closed

```python
def test_a_crashed_pre_hook_blocks_the_call(tmp_path):
    messages = run(
        config("PreToolUse", script(tmp_path, "crash.py", "raise SystemExit(1)")), tmp_path
    )
    assert ran == [] and "hook failed with exit 1" in messages[2].content
```

- **What:** a hook that exits 1 blocks the call. This is the course's rule; Claude Code would let it
  through.

## Try it

1. Change `if code != 0:` in `hooks.py` to `if code == 2:`. Run this file. Check: the crash and
   timeout tests fail. That is Claude Code's behaviour.
