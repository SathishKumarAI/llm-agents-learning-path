# `apps/cli/tests/test_settings.py`

## What this file does
It tests the settings file: the defaults with no file; "always" saved and loaded; an exact command
only; other keys kept; no rule twice; a clear error for broken JSON; a denied command that stays
denied even when it is saved.

## Why it exists
This file holds the rules that let the agent act with no question. Each way it could allow too much
gets a test.

## Block by block

```python
# Only the exact command: a longer one that starts the same way still asks.
assert policy.decide("run_command", {"command": "uv run pytest -q; rm x"}) == "ask"
```

- **What:** a saved command is not a prefix.

```python
save_always(tmp_path, "run_command", {"command": "sudo whoami"})
assert load_policy(tmp_path).decide("run_command", {"command": "sudo whoami"}) == "deny"
```

- **Why `sudo whoami`:** it matches the `sudo` deny rule. If the rule ever broke, the test would
  still do no harm.
