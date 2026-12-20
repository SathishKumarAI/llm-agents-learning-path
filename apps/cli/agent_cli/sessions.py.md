# `apps/cli/agent_cli/sessions.py`

## What this file does
`open_saver(path)` opens the SQLite checkpointer. `SessionsMixin` gives the app: `history`,
`set_history`, `sessions` (saved threads with their first question), `new_thread`, `open_thread`,
and `replay` (draws saved messages with the live widgets).

## Why it exists
The commands need these, and `app.py` must stay small. One concern: the saved conversations.

## How to think about it
The checkpointer already saves every step of every thread (lesson 10). A "session" is a thread ID.
`/resume` is only: pick a thread ID, read its messages, draw them.

## Block by block

### Block 1: async SQLite

```python
saver = AsyncSqliteSaver(await aiosqlite.connect(path))
await saver.setup()
```

- **Why not lesson 10's `SqliteSaver`:** the CLI streams with `agent.astream`, which needs the async
  checkpointer methods. The sync saver does not have them.
- **Why in `on_mount`:** the connection must open in the app's own event loop.

### Block 2: replace the messages

```python
# as_node="model": the update is the model's last step, so the next turn starts clean.
await self.agent.aupdate_state(self._config(), {"messages": messages}, as_node="model")
```

- **What:** `/compact` writes the new message list as if the model node made it. A test checks that
  the next turn still works.

### Block 3: the name `chat_log`

```python
def chat_log(self) -> VerticalScroll:
    # Not "log": Textual's App.log is its logger, and overriding it breaks the app.
```

- **Found:** the first version named it `log()`. Every test failed with
  `AttributeError: 'function' object has no attribute 'system'`: Textual calls `self.log.system(...)`.

## Try it
1. Show the date of each saved conversation in `/resume`. The checkpoint has a `ts` field.
