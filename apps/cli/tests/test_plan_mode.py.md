# `apps/cli/tests/test_plan_mode.py`

## What this file does
It runs the real app headless with a scripted model: `/plan`, then a task. The model writes todos,
then tries to write a file. It checks that the todo list shows, the write is refused with no
question, the file is not written, and `/plan` again turns plan mode off. It also checks that
`AGENTS.md` reaches the model.

## Why it exists
Plan mode is a promise: "nothing changes". The test checks the file system, not the message.

## Block by block

```python
assert not isinstance(app.screen, ApprovalScreen), "plan mode must not ask"
```

- **Why:** a refused call must not ask first. This assert runs after every line.

```python
assert shown and todos.splitlines() == [
    "[x] Read app.py",
    "[~] Add the flag",
    "[ ] Write a test",
]
```

- **Found:** this assert failed at first: Textual's markup ate `[x]`. The fix is `markup=False`
  in `TodoList`.

```python
assert "Always answer in French." in str(model.calls[0][0].content)  # the system message
```

- **What:** the scripted model records its input; the first message of the first call is the
  system prompt.
