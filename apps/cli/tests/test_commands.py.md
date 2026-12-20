# `apps/cli/tests/test_commands.py`

## What this file does
It types each slash command into the real app (headless, scripted model, SQLite in a temporary
folder) and checks the result: the help, an unknown command, the cost, a model change in the same
conversation, `/resume` after a restart, and `/compact` followed by a turn that still works.

## Why it exists
Commands change the saved state. A bug here loses a conversation.

## Block by block

```python
drive(make_app(tmp_path, ["Hi, Ada."]), "I am Ada.", "/clear")
# New starts of the app, on the same SQLite file.
notes, _, _ = drive(make_app(tmp_path, []), "/resume")
```

- **What:** each `drive` is one start of the app. The second and third starts read what the first
  one saved.

```python
if history is not None:
    history.extend(await app.history())
```

- **Why inside the run:** the SQLite connection closes with the app. The first version read the
  history after the app stopped, and got `ValueError: no active connection`.
