# `lessons/10_memory/main.py`

## What this file does
It shows three things about memory: a thread survives a restart, threads stay apart, and the input
tokens of a long chat with and without compaction.

## Why it exists
The CLI (`/resume`) and the website (chat history) both depend on this. And memory has a cost
that most tutorials do not measure: each turn re-reads the whole thread.

## How to think about it
Memory is not in the model. It is a list of messages in a database, keyed by a thread ID. "The
agent remembers" means "our code loaded the old messages and sent them again".

## Block by block

### Block 1: one turn and its cost

```python
def ask(agent: Any, thread: str, text: str) -> tuple[str, int]:
    """One turn. Return the reply and the input tokens that the model read for it."""
    result = agent.invoke({"messages": [("user", text)]}, {"configurable": {"thread_id": thread}})
    last = result["messages"][-1]
    return str(last.content), (last.usage_metadata or {}).get("input_tokens", 0)
```

- **What:** sends only the new message. The checkpointer adds the old ones.
- **Why `input_tokens`:** it is what the model read for this turn: the system prompt, the whole
  thread, and the new message. It is the number that grows.

### Block 2: the restart

```python
first = build_agent(model, [], system_prompt=SYSTEM, checkpointer=open_checkpointer(db))
print("A:", ask(first, "ada", "Remember this: my locker code is 4417.")[0])
del first  # the first program is gone; only the file remains
second = build_agent(model, [], system_prompt=SYSTEM, checkpointer=open_checkpointer(db))
print("A:", ask(second, "ada", "What is my locker code?")[0])
print("A (new thread):", ask(second, "bob", "What is my locker code?")[0])
```

- **What:** a second agent with a **new** checkpointer on the same file knows the code.
- **Why a new checkpointer and not only a new agent:** a new checkpointer has no data in memory.
  Only the file can give it the old thread. That is what a real restart does.
- **Why the `bob` line:** to see what a model does with no memory. In the real run it invented
  "3421". An honest "I do not know" needs a prompt rule, and an eval to check it.

### Block 3: compaction

```python
small = build_agent(
    model,
    [],
    system_prompt=SYSTEM,
    middleware=[compaction(model, trigger=("messages", 6), keep=2)],
    checkpointer=open_checkpointer(db),
)
```

- **What:** when the thread has more than 6 messages, the middleware asks the model for a summary,
  and replaces the old messages with it. The last 2 messages stay as they are.
- **Why such small numbers:** so that compaction runs in a 7-turn demo. Real defaults are in
  `config.py`: 3000 tokens and 6 messages.
- **Why the same model summarizes:** simple. A real app can use a small, cheap model for summaries.

### Block 4: read the saved state

```python
state = small.get_state({"configurable": {"thread_id": "long-compact"}})
print("saved messages:", len(state.values["messages"]))
```

- **What:** `get_state` reads the thread's last checkpoint.
- **What it showed:** 6 saved messages, and the first is the summary. So compaction changes the
  **saved** thread, not only what the model sees for one call.

## Try it

1. Print `state.values["messages"][0].type`. Check: it is `human`. The summary is sent as a user
   message.
