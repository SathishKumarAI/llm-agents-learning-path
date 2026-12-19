# `tests/test_testing.py`

## What this file does
It tests the fake model in `agentkit.testing`.

## Why it exists
Each agent test from lesson 06 on depends on this fake. A bug in the fake makes good code look bad
or bad code look good. A test helper needs its own tests.

## Block by block

### Block 1: bind_tools

```python
model = fake_model("hi")
assert model.bind_tools([]) is model
```

- **What:** `bind_tools` returns the same object, so the script and the record stay in one place.

### Block 2: order and record

```python
model = fake_model(tool_call("add", {"a": 1, "b": 2}), "3")
first = model.invoke([HumanMessage("1 + 2?")])
second = model.invoke([HumanMessage("again")])

assert first.tool_calls[0]["name"] == "add"
assert second.content == "3"
assert [m[0].content for m in model.calls] == ["1 + 2?", "again"]
```

- **What:** replies come in order, and each input is recorded.

### Block 3: one record for each fake

```python
a, b = fake_model("x"), fake_model("y")
a.invoke("q")
assert b.calls == []
```

- **What:** two fakes do not share a record.
- **Why:** a shared list would mix calls from two tests. That bug is hard to find, because each
  test passes alone.

## Try it

1. In `testing.py`, remove `calls=[]` from `fake_model`. Run this file. Check: the last test still
   passes (measured), because Pydantic copies a mutable default for each object.
