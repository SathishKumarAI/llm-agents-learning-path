# `lessons/07_create_agent/test_main.py`

## What this file does
It tests the default crash of `create_agent`, the safe default of `build_agent`, and the logging
middleware on success and on failure.

## Why it exists
The logging bug of this lesson (no log line for a failed call) passed a test that only checked
the success path. The failure-path test was written after the bug was found, and it failed first.

## Block by block

### Block 1: the default crash

```python
def test_plain_create_agent_crashes_when_a_tool_raises():
    agent = create_agent(fake_model(ATLANTIS, "never reached"), [lesson.city_population])
    with pytest.raises(KeyError, match="unknown city"):
        lesson.ask(agent, "Atlantis?")
```

- **What:** proves the default. If a future LangChain version changes it, this test fails, and you
  know that `build_agent` may no longer need `ToolErrorMiddleware`.
- **How to think:** a test can pin down a library's behaviour that your code depends on.

### Block 2: the failure path of the logger

```python
agent = build_agent(
    fake_model(ATLANTIS, "Unknown."), [lesson.city_population], middleware=[lesson.log_tool_calls]
)
lesson.ask(agent, "Atlantis?")
assert "[tool] city_population({'city': 'Atlantis'}) raised KeyError" in capsys.readouterr().out
```

- **What:** `capsys` is a pytest fixture. It catches what the code prints.
- **Why this test:** it failed on the first version of `log_tool_calls` (measured), then passed
  after the `try`/`except` fix.

## Try it

1. Remove the `try`/`except` from `log_tool_calls`. Run `uv run pytest lessons/07_create_agent`.
   Check: only the "raised" test fails.
