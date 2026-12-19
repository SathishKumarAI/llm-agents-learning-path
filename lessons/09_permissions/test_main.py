import importlib.util
from pathlib import Path

from agentkit.permissions import default_policy
from agentkit.testing import fake_model, tool_call

# Lessons are folders, not packages, so load main.py by its path.
_spec = importlib.util.spec_from_file_location("lesson09_main", Path(__file__).with_name("main.py"))
assert _spec and _spec.loader
lesson = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(lesson)

REQUEST = {"action_requests": [{"name": "edit_file", "args": {"path": "a.py"}}]}


def answers(*replies: str):
    """A fake person: returns the replies in order and records each question."""
    asked: list[str] = []
    queue = list(replies)

    def read(prompt: str) -> str:
        asked.append(prompt)
        return queue.pop(0)

    return read, asked


def test_ask_person_maps_yes_no_and_always():
    for reply, expected, always in [("y", "approve", 0), ("n", "reject", 0), ("a", "approve", 1)]:
        read, _ = answers(reply)
        decisions, always_calls = lesson.ask_person(REQUEST, read)
        assert decisions[0]["type"] == expected
        assert len(always_calls) == always


def test_ask_person_treats_an_empty_answer_as_no():
    read, _ = answers("")
    decisions, _ = lesson.ask_person(REQUEST, read)
    assert decisions[0]["type"] == "reject"


def make_project(root: Path) -> None:
    for path, text in lesson.PROJECT.items():
        (root / path).parent.mkdir(parents=True, exist_ok=True)
        (root / path).write_text(text, encoding="utf-8")


EDIT = {
    "path": "shop/pricing.py",
    "old": "    return round(reduced - price * discount, 2)",
    "new": "    return round(reduced, 2)",
}


def test_run_asks_for_the_edit_and_applies_it_after_yes(tmp_path):
    make_project(tmp_path)
    policy = default_policy()
    model = fake_model(tool_call("edit_file", EDIT), "Fixed.")
    read, asked = answers("y")
    result = lesson.run(lesson.make_agent(model, tmp_path, policy), policy, "fix", read)

    assert len(asked) == 1 and "edit_file" in asked[0]
    assert result["messages"][-1].content == "Fixed."
    assert "round(reduced, 2)" in (tmp_path / "shop/pricing.py").read_text()


def test_run_leaves_the_file_alone_after_no(tmp_path):
    make_project(tmp_path)
    policy = default_policy()
    model = fake_model(tool_call("edit_file", EDIT), "OK, I will not change it.")
    read, _ = answers("n")
    lesson.run(lesson.make_agent(model, tmp_path, policy), policy, "fix", read)
    assert "reduced - price * discount, 2" in (tmp_path / "shop/pricing.py").read_text()


def test_always_stops_the_question_for_the_same_command_the_next_time(tmp_path):
    make_project(tmp_path)
    policy = default_policy()
    command = {"command": "pip --version"}
    model = fake_model(
        tool_call("run_command", command, "c1"), tool_call("run_command", command, "c2"), "done"
    )
    read, asked = answers("a")
    lesson.run(lesson.make_agent(model, tmp_path, policy), policy, "check pip", read)
    assert len(asked) == 1  # the second identical call ran with no question
