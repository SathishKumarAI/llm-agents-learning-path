# `lessons/06_tools_manual_loop/test_main.py`

## What this file does
It tests `city_population` and the five paths of the agent loop, with no model server.

## Why it exists
The loop has five ways to end a turn: a direct answer, a tool result, a tool error, an unknown
tool, and the step limit. A loop bug often hides in the path that you did not run by hand.

## How to think about it
The fake model plays a script. `fake_model(tool_call(...), "answer")` means: on the first call ask
for a tool, on the second call answer. Then the test checks what the loop did between the two.

## Block by block

### Block 1: the calculator tests moved

The calculator moved to `agentkit` in lesson 07, and its tests moved with it to
`tests/test_calculator.py`. This file tests `city_population` and the loop.

### Block 2: the tool result goes back

```python
model = fake_model(tool_call("city_population", {"city": "Avalon"}), "About 312,450.")
answer, messages = lesson.run_agent(model, "Population of Avalon?")
...
assert tool_message.tool_call_id == "call_1"
# The second model call saw the tool result.
assert model.calls[1][-1].content == "312450"
```

- **What:** the tool ran, its result has the right ID, and the **second** model call saw it.
- **Why check `model.calls[1]`:** a loop that runs the tool but forgets to send the result would
  pass the other checks. This line proves that the model got the result.

### Block 3: the step limit

```python
looping = fake_model(*[tool_call("calculator", {"expression": "1 + 1"})] * 3)
with pytest.raises(RuntimeError, match="no answer after 3 model calls"):
    lesson.run_agent(looping, "loop", max_steps=3)
```

- **What:** a model that always asks for a tool. The loop must stop after 3 calls.

## Try it

1. Change `max_steps` in the step-limit test to 4. Run it. Check: it fails with
   `no answer after 4 model calls`, not a fake-model error. The script has only 3 replies, but the
   fake starts again at reply 1 when it runs out (measured). So a short script can hide a bug:
   give each test exactly the replies it needs.
