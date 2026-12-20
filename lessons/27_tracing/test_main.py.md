# `lessons/27_tracing/test_main.py`

## What this file does
It gives `print_tree` a trace made of plain objects, and checks the output: the run, the model and
the tool are shown with their times; the middleware step is not.

## Why it exists
A real trace needs MLflow and a run. The print rule (what to show) can be tested in 0.1 s without
either.

## Block by block

```python
span("c", "a", "ChatOllama", "CHAT_MODEL", 1, 60),
...
assert "ChatOllama [CHAT_MODEL] 59 ms" in out and "calculator [TOOL]" in out
assert "Middleware" not in out
```

- **What:** times are in milliseconds here, and `span_rows` converts from nanoseconds. 1 ms to 60 ms
  prints as 59 ms.

## Try it

1. Add a span of type `"RETRIEVER"`. Decide if the tree must show it, and change the rule.
