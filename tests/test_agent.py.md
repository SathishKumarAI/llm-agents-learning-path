# `tests/test_agent.py`

## What this file does
It tests the five promises of `build_agent`: it runs tools, it turns errors into messages, it stops
at the limit, it puts the system prompt first, and it runs extra middleware.

## Why it exists
Every app builds its agent with this function. A broken default here is a broken default in the
terminal agent and in the website.

## Block by block

### Block 1: the error message

```python
messages = run(build_agent(fake_model(tool_call("boom", {"text": "x"}), "sorry"), [boom]))
assert messages[2].content == "Error: 'no such record'"
assert messages[2].status == "error"
```

- **What:** the tool raised `KeyError("no such record")`. The model got `Error: 'no such record'`.
- **Why the quotes:** `str(KeyError("x"))` is `'x'`, with quotes. Other exceptions have no quotes.
- **Why check `status`:** `ToolMessage(status="error")` tells the provider and the UI that this
  result is a failure. Lesson 36 shows it as a red card.

### Block 2: the limit

```python
looping = fake_model(*[tool_call("echo", {"text": "again"})] * 10)
messages = run(build_agent(looping, [echo], max_model_calls=3))
assert "Model call limits exceeded" in messages[-1].content
assert len(looping.calls) == 3
```

- **What:** a model that always asks for a tool. The run stops after 3 model calls.
- **Why check `len(looping.calls)`:** the fake restarts its script when it runs out (lesson 06). So
  the message alone cannot prove the count. The record can.

## Try it

1. Set `max_model_calls=1` in the limit test. Check: `len(looping.calls)` is 1, and the test needs a
   new expected value.
