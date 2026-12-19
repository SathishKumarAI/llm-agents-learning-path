# `lessons/15_mcp_client/test_main.py`

## What this file does
It checks the lesson's server config, and that a new session per call is slower than an open one,
with the local echo server.

## Why it exists
The README's claim "an open session is much faster" is a number. This test keeps it true on every
machine and in CI, with no download.

## Block by block

### Block 1: the echo server

```python
# The test echo server needs no download, so CI can run these tests.
ECHO = Path(__file__).parents[2] / "tests" / "fixtures" / "echo_server.py"
ECHO_SERVERS = {"echo": {"command": sys.executable, "args": [str(ECHO)], "transport": "stdio"}}
```

- **What:** the same Python that runs the tests starts the echo server.

### Block 2: the claim, as a test

```python
new, open_ = asyncio.run(lesson.session_cost(ECHO_SERVERS, {"text": "x"}))
assert new > 5 * open_
```

- **Why 5 times and not 250:** the measured gap was about 250 times. A test needs room for a slow,
  busy CI machine. 5 times still proves the point.
- **Why `open_`:** `open` is a Python built-in name. The trailing `_` avoids hiding it.

## Try it

1. Print `new` and `open_`. Check: compare with the lesson's Step 3 numbers.
