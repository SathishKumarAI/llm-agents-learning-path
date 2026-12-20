"""Lesson 27: tracing. Record a whole agent run (the lead, the researcher, every tool) and read it.

Owns: the traced demo run, the span tree print, and the cost of tracing.
Does not own: enable_tracing and span_rows (agentkit.tracing), the researcher (agentkit.researcher).

Run:  uv run python lessons/27_tracing/main.py [model]
      Then: uv run mlflow ui --backend-store-uri <the sqlite URI that it prints>
"""

import sys
import tempfile
import time
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

from agentkit import config
from agentkit.agent import build_agent
from agentkit.models import get_model
from agentkit.practice_site import serve
from agentkit.researcher import make_browser_researcher
from agentkit.testing import fake_model, tool_call
from agentkit.tools.browser import Browser
from agentkit.tools.calculator import calculator
from agentkit.tracing import enable_tracing, span_rows

TASK = "On {site}/index.html: what is the price of the Volt Cargo, and the status of order 13?"
RUNS = 20


def fake_runs() -> float:
    """Seconds for RUNS small agent runs with a scripted model (no network, no real model)."""
    start = time.perf_counter()
    for _ in range(RUNS):
        model = fake_model(tool_call("calculator", {"expression": "6*7"}), "42")
        build_agent(model, [calculator]).invoke({"messages": [("user", "6*7?")]})
    return time.perf_counter() - start


def print_tree(trace: Any) -> None:
    for depth, name, kind, ms in span_rows(trace):
        if kind in ("CHAT_MODEL", "TOOL", "AGENT") or depth == 0:  # hide middleware steps
            print(f"  {'  ' * depth}{name} [{kind}] {ms:,.0f} ms")


def main(argv: list[str]) -> None:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[attr-defined]
    model = get_model(argv[1] if len(argv) > 1 else config.LLM_MODEL, temperature=0)
    uri = config.TRACING_URI or f"sqlite:///{Path(tempfile.mkdtemp()) / 'traces.db'}"

    untraced = fake_runs()
    start = time.perf_counter()
    enable_tracing(uri, experiment="lesson27")
    import mlflow

    print(f"--- import mlflow and turn tracing on: {time.perf_counter() - start:.1f} s ---")
    traced = fake_runs()
    mlflow.flush_trace_async_logging()
    print(f"--- {RUNS} fake runs: {untraced:.2f} s without tracing, {traced:.2f} s with it ---")

    with serve() as site:
        browser = Browser(allow={urlsplit(site).netloc})
        try:
            lead = build_agent(model, [make_browser_researcher(model, browser)])
            messages = lead.invoke({"messages": [("user", TASK.format(site=site))]})["messages"]
        finally:
            browser.close()
    mlflow.flush_trace_async_logging()
    # Any: search_traces returns a DataFrame or a list, and pyright cannot tell which.
    traces: Any = mlflow.search_traces(
        return_type="list", max_results=1, order_by=["timestamp DESC"]
    )
    trace = traces[0]
    print(f"--- the real run: {(trace.info.execution_duration or 0) / 1000:.1f} s, "
          f"tokens {trace.info.token_usage} ---")  # fmt: skip
    print_tree(trace)
    print(f"  answer: {str(messages[-1].content)[:200]!r}")
    print(f"\nSee it: uv run mlflow ui --backend-store-uri {uri}")


if __name__ == "__main__":
    main(sys.argv)
