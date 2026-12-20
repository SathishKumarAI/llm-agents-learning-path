"""Lesson 25: a browser subagent. The lead agent sees a short report, not every page snapshot.

Owns: the two ways to run the task, the score, and the token count for lesson 25.
Does not own: the researcher subagent (agentkit.researcher) or the browser (agentkit.tools.browser).

Run:  uv run python lessons/25_browser_subagent/main.py [model]
"""

import sys
import time
from typing import Any
from urllib.parse import urlsplit

from langchain_core.messages import BaseMessage

from agentkit import config
from agentkit.agent import build_agent
from agentkit.models import get_model
from agentkit.practice_site import serve
from agentkit.researcher import RESEARCHER, make_browser_researcher
from agentkit.tools.browser import Browser, make_browser_tools

TASK = (
    "On the shop site {site}/index.html: list every e-bike with its price, and give the status of "
    "orders 7, 13 and 15."
)
# Each fact is a set of parts that must all appear. The lead rewrote "Shipped on 2026-05-20" as
# "Shipped (2026-05-20)": the same fact, which an exact-phrase judge scored as wrong.
FACTS = [("2380",), ("3150",), ("shipped", "2026-05-20"), ("out for delivery",), ("being packed",)]


def score(answer: str) -> int:
    # Remove thousands commas: the first judge scored "3,150" as a miss for "3150".
    text = answer.replace(",", "").lower()
    return sum(all(part in text for part in fact) for fact in FACTS)


def tokens(messages: list[BaseMessage]) -> tuple[int, int]:
    """(total input tokens, the largest input of one model call)."""
    used = [(getattr(m, "usage_metadata", None) or {}).get("input_tokens", 0) for m in messages]
    return sum(used), max(used, default=0)


def run(model: Any, site: str, mode: str) -> None:
    browser = Browser(allow={urlsplit(site).netloc})
    runs: list[list[BaseMessage]] = []
    try:
        if mode == "one agent":
            agent = build_agent(model, make_browser_tools(browser), system_prompt=RESEARCHER)
        else:
            agent = build_agent(
                model,
                [make_browser_researcher(model, browser, runs.append)],
                system_prompt="Hand web research to browser_researcher, one clear task at a "
                "time. Then answer with the facts it found.",
            )
        start = time.perf_counter()
        messages = agent.invoke({"messages": [("user", TASK.format(site=site))]})["messages"]
        seconds = time.perf_counter() - start
    finally:
        browser.close()
    lead_total, lead_peak = tokens(messages)
    print(f"--- {mode}: {seconds:.1f} s, {score(str(messages[-1].content))}/{len(FACTS)} facts ---")
    print(f"  lead agent: {lead_total} input tokens, largest call {lead_peak}")
    for n, sub in enumerate(runs, start=1):
        total, peak = tokens(sub)
        print(f"  researcher run {n}: {total} input tokens, largest call {peak}")
    print(f"  answer: {str(messages[-1].content)[:300]!r}")


def main(argv: list[str]) -> None:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[attr-defined]
    model = get_model(argv[1] if len(argv) > 1 else config.LLM_MODEL, temperature=0)
    with serve() as site:
        for mode in ("one agent", "lead + researcher"):
            run(model, site, mode)


if __name__ == "__main__":
    main(sys.argv)
