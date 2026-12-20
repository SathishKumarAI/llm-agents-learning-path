import mlflow
import mlflow.langchain as mlflow_langchain

from agentkit.agent import build_agent
from agentkit.testing import fake_model, tool_call
from agentkit.tools.calculator import calculator
from agentkit.tracing import enable_tracing, span_rows


def test_tracing_is_off_without_a_uri():
    assert enable_tracing("") is False


def test_a_traced_run_has_a_span_for_each_model_and_tool_call(tmp_path):
    assert enable_tracing(f"sqlite:///{tmp_path / 'traces.db'}", experiment="test")
    try:
        model = fake_model(tool_call("calculator", {"expression": "6*7"}), "42")
        build_agent(model, [calculator]).invoke({"messages": [("user", "6*7?")]})
        mlflow.flush_trace_async_logging()
        (trace,) = mlflow.search_traces(return_type="list")
    finally:
        mlflow_langchain.autolog(disable=True)  # other tests must not trace

    rows = span_rows(trace)
    assert rows[0][0] == 0  # the root span: the whole run
    assert [r[2] for r in rows].count("CHAT_MODEL") == 2  # call the tool, then answer
    assert [(r[1], r[2]) for r in rows if r[2] == "TOOL"] == [("calculator", "TOOL")]
    assert all(r[3] >= 0 for r in rows)
