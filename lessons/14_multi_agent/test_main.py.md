# `lessons/14_multi_agent/test_main.py`

## What this file does
It tests the token count, the supervisor's handoff to a subagent, that the supervisor has no file
tools, and the `run_tests` tool.

## Why it exists
The permission claim "the supervisor cannot edit files" must be a fact, not a hope. A test makes a
fake supervisor try, and checks that it fails.

## Block by block

### Block 1: one fake for the whole team

```python
# One shared fake: supervisor asks the explorer, the explorer answers, the supervisor answers.
model = fake_model(tool_call("explorer", {"task": "find the bug"}), "line 3", "Found: line 3.")
```

- **What:** all agents use the same fake, so the replies go out in call order: supervisor, explorer,
  supervisor.

### Block 2: the supervisor cannot edit

```python
model = fake_model(
    tool_call("edit_file", {"path": "shop/pricing.py", "old": "a", "new": "b"}), "ok"
)
result = lesson.make_supervisor(model, tmp_path, []).invoke({"messages": [("user", "go")]})
assert "not a valid tool" in result["messages"][2].content
```

- **What:** the supervisor asks for `edit_file`. It gets an error, because it has no such tool.

## Try it

1. Check that `shop/pricing.py` is unchanged after the second test. Add the assert.
