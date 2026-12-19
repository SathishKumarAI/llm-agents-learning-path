# `tests/test_memory.py`

## What this file does
It tests the memory module: a restart restores a thread, threads stay apart, the thread list has
each thread once, the folder is made, and compaction replaces old turns with a summary.

## Why it exists
"Threads do not see each other" is a privacy rule. On the website, a bug here shows one user's
chat to another user. It needs a test, not a hope.

## Block by block

### Block 1: restart

```python
later = fake_model("You are Ada.")  # as if the program had stopped and started again
say(build_agent(later, [], checkpointer=open_checkpointer(db)), "A", "Who am I?")
assert [m.content for m in later.calls[0]] == ["I am Ada.", "Hello Ada.", "Who am I?"]
```

- **What:** a new model and a new checkpointer on the same file. The model got the old turns.
- **Why check the model's input:** that is the proof of memory. The model's answer is a fake.

### Block 2: privacy

```python
say(agent, "A", "secret for A")
say(agent, "B", "hello")
assert [m.content for m in model.calls[1]] == ["hello"]
```

- **What:** thread B's model call has only B's message, not "secret for A".

### Block 3: compaction

```python
assert len(summarizer.calls) == 1
last_input = model.calls[-1]
assert "SUMMARY: the user is Ada." in last_input[0].content
assert last_input[-1].content == "turn 4"
assert all("turn 0" not in str(m.content) for m in last_input)
```

- **What:** the summarizer ran once; the last model call starts with the summary, ends with the new
  turn, and no longer has the first turn.

## Try it

1. Change the trigger in the compaction test to `("messages", 100)`. Check: the test fails, because
   the summarizer never runs.
