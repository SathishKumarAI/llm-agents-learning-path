# `apps/cli/tests/test_approvals.py`

## What this file does
It runs the real app headless on a temporary folder, with a scripted model, and answers the approval
question with a key: `y` writes the file; `n` does not, and the panel shows `x`; `a` saves the rule
and the next write is not asked; a denied command is refused with no question.

## Why it exists
The approval is the line between "the agent suggests" and "the agent acts on your files". It is
tested the way the person uses it: a question on screen, a key press.

## Block by block

```python
for _ in range(100):  # wait for the question to appear
    if isinstance(app.screen, ApprovalScreen):
        break
    await pilot.pause(0.02)
```

- **Why not `wait_for_complete()` first:** the worker waits for the answer. Waiting for the worker
  before the key press would wait for ever.

```python
assert not isinstance(app.screen, ApprovalScreen), "an extra question was asked"
```

- **What:** the "always" test asks once for two writes. An extra question fails it.

```python
monkeypatch.setattr(cli, "get_model", lambda *a, **k: model)
```

- **Why:** the test uses the real `make_agent` (tools, policy, middleware), and only the model is
  scripted.
