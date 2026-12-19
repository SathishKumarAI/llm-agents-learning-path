import importlib.util
from pathlib import Path

from langchain_core.messages import AIMessage, HumanMessage

from agentkit.testing import fake_model, tool_call

# Lessons are folders, not packages, so load main.py by its path.
_spec = importlib.util.spec_from_file_location("lesson14_main", Path(__file__).with_name("main.py"))
assert _spec and _spec.loader
lesson = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(lesson)


def used(n: int) -> AIMessage:
    return AIMessage(
        "x", usage_metadata={"input_tokens": n, "output_tokens": 1, "total_tokens": n + 1}
    )


def test_tokens_gives_the_total_and_the_largest_call():
    assert lesson.tokens([HumanMessage("q"), used(100), used(300), used(200)]) == (600, 300)


def test_tokens_of_an_empty_run_is_zero():
    assert lesson.tokens([]) == (0, 0)


def test_the_supervisor_delegates_and_the_log_gets_the_subagent_run(tmp_path):
    lesson.make_project(tmp_path)
    # One shared fake: supervisor asks the explorer, the explorer answers, the supervisor answers.
    model = fake_model(tool_call("explorer", {"task": "find the bug"}), "line 3", "Found: line 3.")
    log: list = []
    result = lesson.make_supervisor(model, tmp_path, log).invoke({"messages": [("user", "go")]})

    assert result["messages"][-1].content == "Found: line 3."
    assert len(log) == 1 and log[0][-1].content == "line 3"


def test_the_supervisor_has_no_file_tools_of_its_own(tmp_path):
    lesson.make_project(tmp_path)
    model = fake_model(
        tool_call("edit_file", {"path": "shop/pricing.py", "old": "a", "new": "b"}), "ok"
    )
    result = lesson.make_supervisor(model, tmp_path, []).invoke({"messages": [("user", "go")]})
    assert "not a valid tool" in result["messages"][2].content


def test_run_tests_reports_the_failing_test(tmp_path):
    lesson.make_project(tmp_path)
    assert "1 failed" in lesson.make_run_tests(tmp_path).invoke({})
