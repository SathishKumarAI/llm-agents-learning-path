import importlib.util
from pathlib import Path

import pytest
from langchain.agents import create_agent

from agentkit.agent import build_agent
from agentkit.testing import fake_model, tool_call

# Lessons are folders, not packages, so load main.py by its path.
_spec = importlib.util.spec_from_file_location("lesson07_main", Path(__file__).with_name("main.py"))
assert _spec and _spec.loader
lesson = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(lesson)

ATLANTIS = tool_call("city_population", {"city": "Atlantis"})


def test_plain_create_agent_crashes_when_a_tool_raises():
    agent = create_agent(fake_model(ATLANTIS, "never reached"), [lesson.city_population])
    with pytest.raises(KeyError, match="unknown city"):
        lesson.ask(agent, "Atlantis?")


def test_build_agent_gives_the_tool_error_to_the_model():
    agent = build_agent(fake_model(ATLANTIS, "Unknown."), [lesson.city_population])
    messages = lesson.ask(agent, "Atlantis?")
    assert "unknown city 'Atlantis'" in messages[2].content
    assert messages[-1].content == "Unknown."


def test_log_tool_calls_prints_the_call_and_keeps_the_result(capsys):
    model = fake_model(tool_call("city_population", {"city": "Avalon"}), "312450")
    agent = build_agent(model, [lesson.city_population], middleware=[lesson.log_tool_calls])
    messages = lesson.ask(agent, "Avalon?")

    assert messages[2].content == "312450"
    out = capsys.readouterr().out
    assert "[tool] city_population({'city': 'Avalon'}) -> '312450'" in out


def test_log_tool_calls_also_prints_a_call_that_raised(capsys):
    agent = build_agent(
        fake_model(ATLANTIS, "Unknown."),
        [lesson.city_population],
        middleware=[lesson.log_tool_calls],
    )
    lesson.ask(agent, "Atlantis?")
    assert "[tool] city_population({'city': 'Atlantis'}) raised KeyError" in capsys.readouterr().out
