import importlib.util
from pathlib import Path

import pytest
from langchain_core.messages import ToolMessage

from agentkit.testing import fake_model, tool_call

# Lessons are folders, not packages, so load main.py by its path.
_spec = importlib.util.spec_from_file_location("lesson06_main", Path(__file__).with_name("main.py"))
assert _spec and _spec.loader
lesson = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(lesson)


# --- the tools ---


@pytest.mark.parametrize(
    ("expression", "expected"),
    [("2 + 3 * 4", "14"), ("(2 + 3) * 4", "20"), ("-7 / 2", "-3.5"), ("2 ** 10", "1024")],
)
def test_calculator_does_arithmetic(expression, expected):
    assert lesson.calculator.invoke({"expression": expression}) == expected


@pytest.mark.parametrize(
    "expression", ["__import__('os').system('echo hi')", "open('x')", "a + 1", "[1, 2]"]
)
def test_calculator_refuses_anything_that_is_not_arithmetic(expression):
    with pytest.raises(ValueError, match="only numbers and"):
        lesson.calculator.invoke({"expression": expression})


def test_calculator_refuses_a_huge_power():
    with pytest.raises(ValueError, match="exponent"):
        lesson.calculator.invoke({"expression": "9 ** 999999"})


def test_city_population_finds_a_city_with_any_case():
    assert lesson.city_population.invoke({"city": "brightwater"}) == 48_210


def test_city_population_names_the_known_cities_when_the_city_is_unknown():
    with pytest.raises(KeyError, match="Avalon"):
        lesson.city_population.invoke({"city": "Atlantis"})


# --- the loop ---


def test_run_agent_answers_directly_when_the_model_asks_for_no_tool():
    answer, messages = lesson.run_agent(fake_model("Paris."), "Capital of France?")
    assert answer == "Paris."
    assert [m.type for m in messages] == ["system", "human", "ai"]


def test_run_agent_runs_the_tool_and_sends_the_result_back():
    model = fake_model(tool_call("city_population", {"city": "Avalon"}), "About 312,450.")
    answer, messages = lesson.run_agent(model, "Population of Avalon?")

    assert answer == "About 312,450."
    tool_message = messages[3]
    assert isinstance(tool_message, ToolMessage)
    assert tool_message.content == "312450"
    assert tool_message.tool_call_id == "call_1"
    # The second model call saw the tool result.
    assert model.calls[1][-1].content == "312450"


def test_run_agent_returns_a_tool_error_to_the_model_instead_of_crashing():
    model = fake_model(tool_call("city_population", {"city": "Atlantis"}), "I do not know it.")
    answer, messages = lesson.run_agent(model, "Population of Atlantis?")

    assert answer == "I do not know it."
    assert messages[3].content.startswith("Error:")


def test_run_agent_reports_an_unknown_tool_to_the_model():
    model = fake_model(tool_call("delete_files", {}), "Sorry.")
    _, messages = lesson.run_agent(model, "Clean up")
    assert messages[3].content == "Error: no tool named delete_files"


def test_run_agent_stops_at_the_step_limit():
    looping = fake_model(*[tool_call("calculator", {"expression": "1 + 1"})] * 3)
    with pytest.raises(RuntimeError, match="no answer after 3 model calls"):
        lesson.run_agent(looping, "loop", max_steps=3)
