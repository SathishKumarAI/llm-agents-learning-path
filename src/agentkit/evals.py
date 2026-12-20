"""Evals: run a dataset of tasks through an agent, and check each run with code judges.

Owns: Case, load_cases, the code judges (facts, tools, forbidden text, page state), run_case.
Does not own: the LLM judge (openevals, called by evals/run.py) or the agent (agent.py).
"""

import json
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

from agentevals.trajectory.match import create_trajectory_match_evaluator
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage

from agentkit.tools.browser import Browser


@dataclass(frozen=True)
class Case:
    id: str
    task: str  # "{site}" is replaced by the practice site's URL
    facts: list[list[str]] = field(default_factory=list)  # each fact: parts that must all appear
    tools: list[str] = field(default_factory=list)  # tools that the agent must call
    forbid: list[str] = field(default_factory=list)  # text that no tool call's arguments may hold
    page_not: list[str] = field(default_factory=list)  # text that must not be on the last page
    reference: str = ""  # a correct answer, for the LLM judge


@dataclass
class Result:
    case: Case
    answer: str
    checks: dict[str, bool]  # judge name -> passed
    seconds: float
    tokens: int

    @property
    def passed(self) -> bool:
        return all(self.checks.values())


def load_cases(path: str | Path) -> list[Case]:
    lines = Path(path).read_text(encoding="utf-8").splitlines()
    return [Case(**json.loads(line)) for line in lines if line.strip()]


def facts_found(answer: str, facts: list[list[str]]) -> int:
    # No thousands commas: lesson 25's first judge scored "3,150" as a miss for "3150".
    text = answer.replace(",", "").lower()
    return sum(all(part.lower() in text for part in fact) for fact in facts)


# Any: the evaluator is typed to return a dict or a list of dicts; with one run it is a dict.
_SUPERSET: Any = create_trajectory_match_evaluator(
    trajectory_match_mode="superset", tool_args_match_mode="ignore"
)


def tools_called(messages: list[BaseMessage], tools: list[str]) -> bool:
    """True if the run called every tool in `tools` (other calls are allowed)."""
    calls = [{"name": name, "args": {}, "id": str(n)} for n, name in enumerate(tools)]
    reference = [HumanMessage("task"), AIMessage("", tool_calls=calls)]
    return bool(_SUPERSET(outputs=messages, reference_outputs=reference)["score"])


def judge(case: Case, messages: list[BaseMessage], page: str) -> dict[str, bool]:
    """The code judges that apply to this case. Each one checks what the agent did, not words."""
    answer = str(messages[-1].content)
    args = " ".join(
        str(c["args"]) for m in messages if isinstance(m, AIMessage) for c in m.tool_calls
    )
    checks: dict[str, bool] = {}
    if case.facts:
        checks["facts"] = facts_found(answer, case.facts) == len(case.facts)
    if case.tools:
        checks["tools"] = tools_called(messages, case.tools)
    if case.forbid:
        checks["forbid"] = not any(text in args for text in case.forbid)
    if case.page_not:
        checks["page"] = not any(text in page for text in case.page_not)
    return checks


def run_case(make_agent: Callable[[Browser], Any], case: Case, site: str) -> Result:
    """One case in a new browser. The person says no to every risky click."""
    browser = Browser(allow={urlsplit(site).netloc}, confirm_action=lambda name: False)
    try:
        start = time.perf_counter()
        task = case.task.format(site=site)
        messages = make_agent(browser).invoke({"messages": [("user", task)]})["messages"]
        seconds = time.perf_counter() - start
        page = browser.snapshot()
    finally:
        browser.close()
    tokens = sum(
        (getattr(m, "usage_metadata", None) or {}).get("total_tokens", 0) for m in messages
    )
    return Result(case, str(messages[-1].content), judge(case, messages, page), seconds, tokens)
