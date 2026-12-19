# `tests/test_shell.py`

## What this file does
It tests `run_command`: exit code and output, stderr, the working folder, the timeout, and the
output limit.

## Why it exists
The first version had a timeout that did not work. The test that should have caught it only
checked the **message** ("timeout: ..."). The message was right, but the command ran for the full
10 s. A green test hid the bug.

## How to think about it
A test of a limit must measure the limit. For a timeout, measure the time. For an output limit,
measure the length. A test that checks only the message proves only the message.

## Block by block

### Block 1: the timeout, measured

```python
def test_run_command_stops_a_command_at_the_timeout(tmp_path: Path):
    start = time.perf_counter()
    out = run_command(f'{PY} -c "import time; time.sleep(10)"', tmp_path, timeout_s=1)
    assert out == "timeout: the command ran for more than 1 s and was stopped"
    # The command runs under a shell. Killing only the shell leaves the command running.
    assert time.perf_counter() - start < 5
```

- **What:** a 10 s sleep with a 1 s timeout must return in less than 5 s.
- **History:** with the first `run_command`, this test failed (10.0 s). With the tree kill, it takes
  1.12 s (`pytest --durations`).
- **Why 5 s and not 1.5 s:** CI machines are slow and busy. A limit that is too tight fails for no
  real reason, and people learn to ignore it.

### Block 2: the commands

```python
PY = f'"{sys.executable}"'
```

- **What:** the tests run Python itself, not `sleep` or `ls`.
- **Why:** `sleep` and `ls` do not exist in `cmd.exe` on Windows. Python exists on every CI machine
  that runs these tests.

## Try it

1. Change `_kill_tree` to do nothing. Run `uv run pytest tests/test_shell.py --durations=1`.
   Check: the timeout test fails and takes about 10 s.
