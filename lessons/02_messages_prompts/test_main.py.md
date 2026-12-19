# `lessons/02_messages_prompts/test_main.py`

## What this file does
It tests the lesson 02 rules with a fake model: the message order, the history, and the few-shot
pairs.

## Why it exists
Each rule in `main.py.md` says "a test checks it". This file is those tests. If a rule breaks, a
test names it.

## How to think about it
The model's text is not under test. The **shape** is: which messages go in, in which order, and
what comes back. `FakeMessagesListChatModel` gives a fixed reply, so the shape is the only thing
that can change.

## Block by block

### Block 1: message order

```python
messages = lesson.PROMPT.invoke(
    {"role": "tutor", "max_words": 10, "history": history, "question": "What is my name?"}
).to_messages()

assert [m.type for m in messages] == ["system", "human", "ai", "human"]
```

- **What:** fills the template with a 2-message history and checks the 4 types in order.
- **Why check `.type`:** the type is what the provider SDK turns into a role. A wrong order (for
  example the question before the history) would still be valid, but the model would answer the
  wrong thing.

### Block 2: history grows by two

```python
model = FakeMessagesListChatModel(responses=[AIMessage("Hello, Ada.")])
text, history = lesson.chat(model, [], "My name is Ada.")
assert [m.type for m in history] == ["human", "ai"]
```

- **What:** one turn adds the question and the reply.
- **Why `FakeMessagesListChatModel` here and `GenericFakeChatModel` in lesson 01:** both return
  fixed messages. `FakeMessagesListChatModel` takes a plain list, so the test reads shorter.

### Block 3: the input list is not changed

```python
history: list = []
lesson.chat(model, history, "hi")
assert history == []
```

- **What:** after the call, the list that the caller gave is still empty.
- **How to think:** this test exists because the bug is easy to write and hard to see. Two chats
  that share one list would mix their turns, and no error would show.

### Block 4: few-shot pairs

```python
for question, answer in zip(lesson.FEW_SHOT[::2], lesson.FEW_SHOT[1::2], strict=True):
    assert question.type == "human"
    assert answer.type == "ai"
```

- **What:** each even item is `human`, each odd item is `ai`.
- **Why `strict=True`:** `zip` stops at the shorter list. `strict=True` raises an error if the
  lengths differ, so a missing answer cannot hide.

### Block 5: strip

```python
model = FakeMessagesListChatModel(responses=[AIMessage("  fix(api): reject empty body \n")])
subject = lesson.commit_subject(model, "the api crashed on an empty body")
assert subject == "fix(api): reject empty body"
```

- **What:** spaces and the new line are removed.

## Try it

1. Delete the last `AIMessage` from `FEW_SHOT`. Run `uv run pytest lessons/02_messages_prompts`.
   Check: the pairs test fails. Then put it back.
