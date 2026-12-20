"""Tracing: record every model call, tool call and middleware step of an agent run, with MLflow.

Owns: enable_tracing() and span_rows(), a flat view of one trace for printing and tests.
Does not own: where traces go (config.TRACING_URI) or the agent (agent.py).
"""

from typing import Any

from agentkit import config


def enable_tracing(uri: str = config.TRACING_URI, experiment: str = "agentkit") -> bool:
    """Trace all LangChain and LangGraph runs from now on. Returns False when uri is empty."""
    if not uri:
        return False
    import mlflow  # a slow import (lesson 27 measured it), so only when tracing is on
    import mlflow.langchain as mlflow_langchain

    mlflow.set_tracking_uri(uri)
    mlflow.set_experiment(experiment)
    mlflow_langchain.autolog()
    return True


def span_rows(trace: Any) -> list[tuple[int, str, str, float]]:
    """(depth, name, span type, milliseconds) for each span, in start order."""
    spans = sorted(trace.data.spans, key=lambda s: s.start_time_ns)
    parent = {s.span_id: s.parent_id for s in spans}

    def depth(span_id: str | None) -> int:
        return 0 if parent.get(span_id) is None else 1 + depth(parent[span_id])

    return [
        (depth(s.span_id), s.name, s.span_type, (s.end_time_ns - s.start_time_ns) / 1e6)
        for s in spans
    ]
