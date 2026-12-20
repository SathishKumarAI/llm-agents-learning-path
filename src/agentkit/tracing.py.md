# `src/agentkit/tracing.py`

## What this file does
`enable_tracing(uri)` turns on MLflow tracing for all LangChain and LangGraph runs. `span_rows(trace)`
gives each span of a trace as `(depth, name, type, milliseconds)`.

## Why it exists
The CLI and the web app (later steps) call `enable_tracing()` once at start. With `TRACING_URI`
empty, it does nothing.

## Block by block

### Block 1: on, or nothing

```python
if not uri:
    return False
import mlflow  # a slow import (lesson 27 measured it), so only when tracing is on
import mlflow.langchain as mlflow_langchain

mlflow.set_tracking_uri(uri)
mlflow.set_experiment(experiment)
mlflow_langchain.autolog()
```

- **Why the import is inside:** `import mlflow` took 3.4 s. A CLI that starts in 3.4 s more for a
  feature that is off is a bad CLI.
- **Why `as mlflow_langchain`:** `mlflow.langchain` is a submodule that `mlflow` loads lazily, and
  pyright reports `"langchain" is not exported from module "mlflow"` for the dotted name.
- **`autolog()`:** a LangChain callback on every run. No change to the agent code.

### Block 2: a flat tree

```python
spans = sorted(trace.data.spans, key=lambda s: s.start_time_ns)
parent = {s.span_id: s.parent_id for s in spans}

def depth(span_id: str | None) -> int:
    return 0 if parent.get(span_id) is None else 1 + depth(parent[span_id])
```

- **What:** depth = the number of parents up to the root. A print with two spaces for each level
  gives the tree.

## Try it

1. Call `enable_tracing("")`. Check: it returns `False`, and `"mlflow" in sys.modules` is `False`.
