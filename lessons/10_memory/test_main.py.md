# `lessons/10_memory/test_main.py`

## What this file does
It tests `ask` (reply and input tokens) and `long_chat` (every turn sent, one count each, the whole
history in the last call).

## Why it exists
The token numbers in the README come from `ask`. If `ask` reads the wrong field, every number in
the lesson is wrong. These tests pin down where the numbers come from.

## Block by block

### Block 1: a reply with token counts

```python
def reply(text: str, input_tokens: int) -> AIMessage:
    usage = {"input_tokens": input_tokens, "output_tokens": 1, "total_tokens": input_tokens + 1}
    return AIMessage(content=text, usage_metadata=usage)
```

- **What:** a fake reply with known token counts, as a real provider sends them.

### Block 2: the whole history

```python
# The last call saw the whole history: 7 questions and 6 earlier answers.
assert len(model.calls[-1]) == 2 * len(lesson.TURNS) - 1
```

- **What:** the 7th call got 13 messages: 7 questions and 6 answers. This is the growth that the
  README measures in tokens.
- **Why there is no system message in the count:** the fake records what the model got. Here the
  agent has no system prompt, so there are only user and AI messages.

## Try it

1. Add `system_prompt="x"` to the agent in the last test. Check: the count is one more.
