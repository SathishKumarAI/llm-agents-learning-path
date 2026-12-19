import importlib.util
from pathlib import Path

from agentkit.agent import build_agent
from agentkit.testing import fake_model, tool_call
from agentkit.tools.files import make_file_tools

# Lessons are folders, not packages, so load main.py by its path.
_spec = importlib.util.spec_from_file_location("lesson08_main", Path(__file__).with_name("main.py"))
assert _spec and _spec.loader
lesson = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(lesson)

BUG = "    return round(reduced - price * discount, 2)"
FIX = "    return round(reduced, 2)"


def run_agent(root: Path, *replies) -> str:
    agent = build_agent(fake_model(*replies), make_file_tools(root), system_prompt=lesson.SYSTEM)
    return agent.invoke({"messages": [("user", lesson.TASK)]})["messages"][-1].content


def test_the_demo_project_starts_with_a_failing_test(tmp_path):
    lesson.make_project(tmp_path)
    assert "1 failed" in lesson.check(tmp_path)


def test_a_correct_edit_makes_the_test_pass(tmp_path):
    lesson.make_project(tmp_path)
    run_agent(
        tmp_path,
        tool_call("read_file", {"path": "shop/pricing.py"}, "c1"),
        tool_call("edit_file", {"path": "shop/pricing.py", "old": BUG, "new": FIX}, "c2"),
        "Fixed.",
    )
    assert "1 passed" in lesson.check(tmp_path)


def test_check_does_not_trust_an_agent_that_only_says_it_fixed_the_bug(tmp_path):
    lesson.make_project(tmp_path)
    answer = run_agent(tmp_path, "Fixed the bug in pricing.py.")
    assert answer == "Fixed the bug in pricing.py."
    assert "1 failed" in lesson.check(tmp_path)


def test_an_edit_of_a_file_that_does_not_exist_goes_back_to_the_model(tmp_path):
    lesson.make_project(tmp_path)
    agent = build_agent(
        fake_model(tool_call("edit_file", {"path": "shop/shop.py", "old": "a", "new": "b"}), "ok"),
        make_file_tools(tmp_path),
    )
    messages = agent.invoke({"messages": [("user", "fix")]})["messages"]
    assert messages[2].content.startswith("Error:")
    assert messages[2].status == "error"
