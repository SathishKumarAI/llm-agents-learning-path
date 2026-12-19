import importlib.util
from pathlib import Path

from agentkit.agent import build_agent
from agentkit.testing import fake_model

# Lessons are folders, not packages, so load main.py by its path.
_spec = importlib.util.spec_from_file_location("lesson13_main", Path(__file__).with_name("main.py"))
assert _spec and _spec.loader
lesson = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(lesson)


def specialist(*replies: str):
    """An agent with no tools whose replies are scripted. Records what it was asked."""
    model = fake_model(*replies)
    return build_agent(model, []), model


def desk(route: str, data_replies=("x",), policy_replies=("x",)):
    data, data_model = specialist(*data_replies)
    policy, policy_model = specialist(*policy_replies)
    graph = lesson.build_desk(lambda q: route, {"data": data, "policy": policy})
    return graph, data_model, policy_model


def test_a_data_question_goes_to_the_data_specialist_only():
    graph, data_model, policy_model = desk("data", data_replies=("There are 3 open tickets.",))
    result = graph.invoke({"question": "How many open tickets?"})

    assert result["route"] == "data"
    assert result["answer"] == "There are 3 open tickets."
    assert len(data_model.calls) == 1 and policy_model.calls == []


def test_a_policy_answer_with_no_source_is_sent_back_once_with_feedback():
    graph, _, policy_model = desk("policy", policy_replies=("30 days.", "30 days. [returns.md]"))
    result = graph.invoke({"question": "How long can I return a bike?"})

    assert result["answer"] == "30 days. [returns.md]"
    assert result["tries"] == 2
    assert "did not pass the check" in policy_model.calls[1][-1].content


def test_the_loop_stops_after_max_tries_and_says_so():
    graph, _, policy_model = desk("policy", policy_replies=("no source",) * 5)
    result = graph.invoke({"question": "Return window?"})

    assert result["tries"] == lesson.MAX_TRIES
    assert len(policy_model.calls) == lesson.MAX_TRIES
    assert result["answer"].startswith("I could not give a checked answer")


def test_an_other_question_gets_the_polite_reply_and_no_specialist_runs():
    graph, data_model, policy_model = desk("other")
    result = graph.invoke({"question": "Tell me a joke"})

    assert result["answer"] == lesson.OTHER_REPLY
    assert data_model.calls == [] and policy_model.calls == []


def test_check_rules():
    assert lesson.check("data", "There are 3.") is None
    assert lesson.check("data", "There are some.") is not None
    assert lesson.check("policy", "30 days. [returns.md]") is None
    assert lesson.check("policy", "30 days.") is not None


def test_check_refuses_a_source_that_is_not_a_handbook_file():
    # llama3.1:8b copied the prompt's placeholder "[source.md]" in the first live run.
    assert lesson.check("policy", "60 days. [source.md]") is not None
    assert lesson.check("policy", "60 days. [products.md]") is not None
    assert lesson.check("policy", "60 days. [returns.md]") is None
