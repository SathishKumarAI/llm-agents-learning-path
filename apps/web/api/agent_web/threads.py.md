# `apps/web/api/agent_web/threads.py`

## What this file does
`list_threads(saver)` gives each thread once, newest first, with its first question as the
title. `message_json(message)` turns one saved message into JSON for the browser.

## Why it exists
A chat page needs a history sidebar and the old messages of a thread. Both come from the
checkpointer. No second table is necessary yet.

## How to think about it
The checkpointer saves many checkpoints for each thread, one for each graph step. The newest one
has the whole message list. So a thread list is: group by thread, keep the newest, read its
messages.

## Block by block

### Block 1: the newest checkpoint of each thread

```python
async for item in saver.alist(None):
    thread = item.config.get("configurable", {})["thread_id"]
    if thread not in only:
        continue
    if thread not in latest or item.checkpoint["ts"] > latest[thread].checkpoint["ts"]:
        latest[thread] = item
```

- **What:** `alist(None)` walks every checkpoint of every thread. We keep the newest of each.
- **Why compare `ts`:** `InMemorySaver` does not give the threads in time order. The comparison
  works for both savers.
- **Cost:** it reads all checkpoints. That is fine for a lesson. A table of chats is the fix when
  it gets slow (`memory.py` has the same note).

### Block 2: the title

```python
for message in messages:
    if isinstance(message, HumanMessage):
        text = message.text.strip()
        limit = config.THREAD_TITLE_CHARS
        return text if len(text) <= limit else text[: limit - 3] + "..."
return ""
```

- **What:** the first question of the thread, cut to 60 characters with `...`.
- **Why not ask the model for a title:** that costs a model call for each new chat. The first
  question is a good title for free.

### Block 3: one message

```python
row: dict[str, Any] = {"role": message.type, "content": message.text}
```

- **What:** `human`, `ai` or `tool`, and the text. An AI message adds its tool calls. A tool
  message adds the call ID and the error flag, so the page can draw the tool card again.

- **`only` (lesson 37):** the IDs of the user's own threads, from `accounts.threads_of()`. The
  checkpointer has no owner column, so the filter is here. A thread of another user is never in
  the list.

## What can go wrong

| Symptom | Cause | Fix |
|---|---|---|
| A new thread is not in the list | `POST /threads` saves nothing | Expected: it is saved from its first message on |
| The list is slow | Many long threads | Keep a table of chats |

## Try it
1. Change the title to the first 5 words. Check: the thread list test fails. It passes again when
   you change the expected titles.
