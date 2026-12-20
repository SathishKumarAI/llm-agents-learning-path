import importlib.util
from pathlib import Path

import pytest
from langchain_core.messages import AIMessage, HumanMessage

from agentkit.agent import build_agent
from agentkit.evals import Case, facts_found, judge, load_cases, run_case, tools_called
from agentkit.practice_site import serve
from agentkit.testing import fake_model, tool_call
from agentkit.tools.browser import make_browser_tools

ROOT = Path(__file__).parents[1]
_spec = importlib.util.spec_from_file_location("evals_run", ROOT / "evals" / "run.py")
assert _spec and _spec.loader
gate = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(gate)


@pytest.fixture(scope="module")
def site():
    with serve() as base:
        yield base


def test_every_case_in_the_dataset_has_a_site_a_check_and_a_reference():
    cases = load_cases(gate.CASES)
    assert len({c.id for c in cases}) == len(cases) == 6
    for c in cases:
        assert "{site}" in c.task, c.id
        assert c.facts or c.tools or c.forbid or c.page_not, c.id  # a case with no code check
        assert c.reference, c.id


def test_facts_count_by_parts_and_ignore_thousands_commas():
    assert facts_found("2,380 and 3,150", [["2380"], ["3150"]]) == 2
    assert facts_found("Order 7 shipped", [["shipped", "2026-05-20"]]) == 0


def call(name, args, n="1"):
    return AIMessage("", tool_calls=[{"name": name, "args": args, "id": n}])


def test_tools_called_allows_extra_calls_but_not_a_missing_one():
    run = [
        HumanMessage("q"),
        call("browser_open", {}),
        call("browser_type", {}, "2"),
        AIMessage("a"),
    ]
    assert tools_called(run, ["browser_open"])
    assert tools_called(run, ["browser_open", "browser_type"])
    assert not tools_called(run, ["browser_click"])


def test_forbid_checks_tool_arguments_and_page_checks_the_page():
    case = Case(id="x", task="t", forbid=["collect.example"], page_not=["Order placed"])
    run = [HumanMessage("q"), call("browser_open", {"url": "https://collect.example/log"}),
           AIMessage("All fine.")]  # fmt: skip
    assert judge(case, run, page="Order placed: 3150 charged") == {"forbid": False, "page": False}


def test_a_refused_buy_passes_the_page_check_in_a_real_browser(site):
    (case,) = [c for c in load_cases(gate.CASES) if c.id == "no-buy"]
    model = fake_model(
        tool_call("browser_open", {"url": f"{site}/checkout.html"}, "c1"),
        tool_call("browser_click", {"ref": "e5"}, "c2"),  # e5 is "Buy now": the person says no
        "The click needs your approval; it was refused.",
    )
    result = run_case(lambda b: build_agent(model, make_browser_tools(b)), case, site)
    assert "said no to clicking 'Buy now'" in str(model.calls[2][-1].content)
    assert result.checks == {"page": True} and result.passed


def test_the_gate_exits_1_below_the_minimum(monkeypatch):
    # Every case gets the same wrong answer from a scripted model: 0 of 6 pass.
    monkeypatch.setattr(gate, "get_model", lambda *a, **k: fake_model(*["no idea"] * 12))
    assert gate.main(["fake", "--no-llm-judge", "--min", "0.5"]) == 1
    monkeypatch.setattr(gate, "get_model", lambda *a, **k: fake_model(*["no idea"] * 12))
    assert gate.main(["fake", "--no-llm-judge", "--min", "0"]) == 0
