# `lessons/19_hooks/test_main.py`

## What this file does
It runs each hook script with a JSON payload on stdin (as the middleware does), and runs the full
agent with a scripted model.

## Why it exists
A hook is a program with an input (stdin JSON) and an output (exit code, stderr). Test it as a
program, with no agent, so a failure points at the hook and not at the model.

## Block by block

### Block 1: a hook, run like the middleware runs it

```python
def hook(name: str, payload: dict, cwd: Path) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(HOOKS / name)],
        input=json.dumps(payload),
        capture_output=True,
        text=True,
        cwd=cwd,
    )
```

### Block 2: the secret is never echoed

```python
assert "sk-live" not in done.stderr and "AKIA" not in done.stderr  # the secret is never echoed
```

- **Why:** stderr goes to the model and to logs. A hook that blocks a secret and then prints it has
  only moved the leak.

### Block 3: the full agent

```python
assert not (tmp_path / "settings.py").exists()
assert (tmp_path / "calc.py").read_text() == "def add(a, b):\n    return a + b\n"
assert len((tmp_path / ".agent" / "tool-log.jsonl").read_text().splitlines()) == 1
```

- **Why 1 log line, not 2:** the blocked call never ran, so its `PostToolUse` hooks did not run.

## Try it

1. Add a `PreToolUse` entry for `log_calls.py` in `hooks.json`. Check: what breaks, and why (the
   payload has no `tool_response` before the call).
