# `apps/cli/tests/test_events.py`

## What this file does
It runs scripted turns through `turn_events` and checks the events: the tool call with its
arguments, the result, the text, the end; a tool error marked as an error; a second turn that
remembers the first.

## Why it exists
The event order is the contract between the agent and every UI. It is tested here without a UI.

## Block by block

```python
assert events[0] == ToolCall("c1", "calculator", {"expression": "6*7"})
assert events[1] == ToolResult("c1", "42", error=False)
```

- **What:** the call comes before its result, and both have the same ID, so the UI can find the
  panel.
