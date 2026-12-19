"""Lesson 18: skills. The agent sees each skill's one-line description, and loads the body on use.

Owns: the questions, the three modes, and the measurement for lesson 18.
Does not own: finding and loading skills (agentkit.skills).

Run:  uv run python lessons/18_skills/main.py [model]
"""

import re
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

from langchain_core.messages.utils import count_tokens_approximately

from agentkit import config
from agentkit.agent import build_agent
from agentkit.models import get_model
from agentkit.sample_data import build_shop_db
from agentkit.skills import discover_skills, make_skill_tools, skills_prompt
from agentkit.tools.calculator import calculator
from agentkit.tools.sql import make_sql_tools

SKILLS = Path(__file__).with_name("skills")
BASE = "You help the staff of Brightwater Bikes. Use the tools. Answer briefly."

# question, a check of the final answer
QUESTIONS = [
    (
        "I rode my Trail Blazer 29 and return it after 12 days. How much money do I get back?",
        lambda a: "1232.5" in a.replace(",", ""),
    ),
    (
        "I return a Kid Spark 20 after 35 days. It was never ridden. What is my refund?",
        # A zero amount, but not the "0.00" inside "$310.00" (the first check passed that).
        lambda a: (
            "no refund" in a.lower() or bool(re.search(r"(?<![\d.,])\$?0(\.00)?(?![\d.])", a))
        ),
    ),
    (
        "Make the sales report for November 2026.",
        lambda a: "3240" in a.replace(",", ""),
    ),
]


def system_prompt(mode: str) -> str:
    skills = discover_skills(SKILLS)
    if mode == "none":
        return BASE
    if mode == "inline":  # every skill body, in every call
        return BASE + "\n\n" + "\n\n".join(s.body() for s in skills)
    return BASE + "\n\n" + skills_prompt(skills)  # "load": one line for each skill


def run_mode(model: Any, db: Path, mode: str) -> tuple[int, int, float]:
    """Score, total input tokens and seconds for the three questions in one mode."""
    tools = [*make_sql_tools(db), calculator]
    if mode == "load":
        tools += make_skill_tools(discover_skills(SKILLS))
    agent = build_agent(model, tools, system_prompt=system_prompt(mode))
    score = tokens = 0
    start = time.perf_counter()
    for question, check in QUESTIONS:
        messages = agent.invoke({"messages": [("user", question)]})["messages"]
        answer = str(messages[-1].content)
        calls = [c for m in messages for c in getattr(m, "tool_calls", None) or []]
        loaded = [c["args"].get("name") for c in calls if c["name"] == "load_skill"]
        tokens += sum(
            (getattr(m, "usage_metadata", None) or {}).get("input_tokens", 0) for m in messages
        )
        score += bool(check(answer))
        print(f"    {'OK  ' if check(answer) else 'MISS'} loaded={loaded} {answer[:110]!r}")
    return score, tokens, time.perf_counter() - start


def main(argv: list[str]) -> None:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[attr-defined]
    model = get_model(argv[1] if len(argv) > 1 else config.LLM_MODEL, temperature=0)
    db = build_shop_db(Path(tempfile.mkdtemp()) / "shop.sqlite")
    print("--- system prompt size, approximate tokens ---")
    for mode in ("none", "inline", "load"):
        print(f"  {mode}: {count_tokens_approximately([('system', system_prompt(mode))])}")
    for mode in ("none", "inline", "load"):
        print(f"--- mode: {mode} ---")
        score, tokens, seconds = run_mode(model, db, mode)
        print(f"  score {score}/{len(QUESTIONS)}, {tokens} input tokens, {seconds:.1f} s")


if __name__ == "__main__":
    main(sys.argv)
