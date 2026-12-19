import importlib.util
from pathlib import Path

import pytest

from agentkit.agent import build_agent
from agentkit.skills import discover_skills, make_skill_tools
from agentkit.testing import fake_model, tool_call

# Lessons are folders, not packages, so load main.py by its path.
_spec = importlib.util.spec_from_file_location("lesson18_main", Path(__file__).with_name("main.py"))
assert _spec and _spec.loader
lesson = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(lesson)


def test_the_lesson_has_two_skills_with_descriptions():
    skills = discover_skills(lesson.SKILLS)
    assert [s.name for s in skills] == ["monthly-report", "refund-calculator"]
    assert all(len(s.description) > 20 for s in skills)


def test_the_load_prompt_has_the_descriptions_and_not_the_bodies():
    prompt = lesson.system_prompt("load")
    assert "refund-calculator:" in prompt and "85% of the price" not in prompt


def test_the_inline_prompt_has_every_body():
    assert "85% of the price" in lesson.system_prompt("inline")
    assert "Total" in lesson.system_prompt("inline")


@pytest.mark.parametrize(
    ("answer", "right"),
    [
        ("Your refund is **$0**.", True),
        ("**Refund: $0.00**", True),
        ("There is no refund.", True),
        ("you get $310.00 back", False),  # the case that the first check passed by mistake
        ("$1,230.00", False),
    ],
)
def test_the_zero_refund_check(answer, right):
    assert lesson.QUESTIONS[1][1](answer) is right


def test_an_agent_can_load_a_skill_and_read_its_examples():
    skills = discover_skills(lesson.SKILLS)
    model = fake_model(
        tool_call("load_skill", {"name": "refund-calculator"}, "c1"),
        tool_call("read_skill_file", {"name": "refund-calculator", "path": "examples.md"}, "c2"),
        "1232.5",
    )
    messages = build_agent(model, make_skill_tools(skills)).invoke({"messages": [("user", "q")]})[
        "messages"
    ]
    assert "85% of the price" in messages[2].content
    assert "1232.5" in messages[4].content
