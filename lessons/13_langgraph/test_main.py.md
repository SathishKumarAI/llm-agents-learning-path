# `lessons/13_langgraph/test_main.py`

## What this file does
It tests every path through the desk graph: data, policy with one retry, the retry limit, "other",
and the check rules (including an invented source).

## Why it exists
A graph bug is usually a wrong arrow: a retry that never stops, or a path that skips the check.
These tests run each path with scripted specialists, so the only thing under test is the graph.

## How to think about it
Fix every choice that is not under test. The route is a `lambda` that always returns the same
value. Each specialist is an agent with a scripted fake model. Then each test can check one path
exactly.

## Block by block

### Block 1: a scripted desk

```python
def desk(route: str, data_replies=("x",), policy_replies=("x",)):
    data, data_model = specialist(*data_replies)
    policy, policy_model = specialist(*policy_replies)
    graph = lesson.build_desk(lambda q: route, {"data": data, "policy": policy})
    return graph, data_model, policy_model
```

- **What:** a desk with a fixed route and two scripted specialists. It returns the fake models too,
  so a test can see who was called and with what.

### Block 2: the retry with feedback

```python
graph, _, policy_model = desk("policy", policy_replies=("30 days.", "30 days. [returns.md]"))
result = graph.invoke({"question": "How long can I return a bike?"})

assert result["answer"] == "30 days. [returns.md]"
assert result["tries"] == 2
assert "did not pass the check" in policy_model.calls[1][-1].content
```

- **What:** the first answer has no source; the second does. The second call got the feedback.

### Block 3: the invented source

```python
assert lesson.check("policy", "60 days. [source.md]") is not None
assert lesson.check("policy", "60 days. [products.md]") is not None
assert lesson.check("policy", "60 days. [returns.md]") is None
```

- **What:** `[source.md]` (copied from a prompt) and `[products.md]` (invented in lesson 12) fail.
- **History:** this test failed on the first `check` and passed after the `SOURCES` fix.

## Try it

1. Remove `& SOURCES` from `check` (keep `not cited`). Run the tests. Check: only the invented-source
   test fails.
