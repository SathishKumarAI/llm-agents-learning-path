# `tests/test_tracing.py`

## What this file does
It checks that tracing is off with no URI, and that a traced run with a scripted model has a root
span, two model spans and one tool span.

## Why it exists
It proves that `autolog()` sees our agent (`build_agent` with its middleware), with no model and no
network, in CI.

## Block by block

```python
try:
    ...
    mlflow.flush_trace_async_logging()
    (trace,) = mlflow.search_traces(return_type="list")
finally:
    mlflow_langchain.autolog(disable=True)  # other tests must not trace
```

- **`flush_trace_async_logging()`:** MLflow writes traces on a background thread. Without the flush,
  the search can find nothing.
- **`(trace,) =`:** exactly one trace, in a new database. Two would mean an earlier run leaked in.
- **`disable=True`:** `autolog()` is global. Without it, every later test writes traces.

## Try it

1. Remove the `finally` block. Run all tests. Check: they are slower.
