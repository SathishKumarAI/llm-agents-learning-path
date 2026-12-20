# `lessons/27_tracing/main.py`

## What this file does
It measures what tracing costs (20 scripted runs without it and with it), then traces lesson 25's
lead agent and browser researcher on the practice site, and prints the span tree.

## Why it exists
A tool that measures must also be measured. And a trace is best learned from a real run with
nested agents, where the tree shows something that the total time hides.

## Block by block

### Block 1: the cost

```python
untraced = fake_runs()
start = time.perf_counter()
enable_tracing(uri, experiment="lesson27")
import mlflow
...
traced = fake_runs()
```

- **Why scripted runs:** a real model's time changes by seconds from run to run. Scripted runs take
  milliseconds, so the cost of tracing is visible.
- **Why `import mlflow` after `enable_tracing`:** it is already loaded then. The 3.4 s that the
  first line prints is the real import.

### Block 2: the tree

```python
for depth, name, kind, ms in span_rows(trace):
    if kind in ("CHAT_MODEL", "TOOL", "AGENT") or depth == 0:  # hide middleware steps
        print(f"  {'  ' * depth}{name} [{kind}] {ms:,.0f} ms")
```

- **Why hide middleware:** each model call has a `before_model` and an `after_model` span. They take
  about 0 ms and fill the screen. The MLflow UI still shows them.

### Block 3: the real run

```python
traces: Any = mlflow.search_traces(return_type="list", max_results=1, order_by=["timestamp DESC"])
```

- **Why the newest:** the 20 scripted runs are in the same store.

## Try it

1. Remove the `if` in Block 2. Check: count the middleware spans.
