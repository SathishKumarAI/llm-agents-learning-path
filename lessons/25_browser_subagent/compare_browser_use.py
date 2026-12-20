"""Lesson 25, part 2: the same task with Browser Use, an open-source browser agent library.

Owns: running Browser Use on the practice site with the same local model.
Does not own: our researcher (main.py) or the practice site.

Run (Browser Use is not a dependency of this repo; uv adds it for this one run):
    uv run --with browser-use==1.0.12 python lessons/25_browser_subagent/compare_browser_use.py
"""

import asyncio
import importlib.util
import sys
import time
from pathlib import Path

from browser_use import Agent, Browser  # type: ignore[import-not-found]
from browser_use.llm import ChatOpenAI  # type: ignore[import-not-found]

from agentkit import config
from agentkit.practice_site import serve

_spec = importlib.util.spec_from_file_location("lesson25_main", Path(__file__).with_name("main.py"))
assert _spec and _spec.loader
lesson = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(lesson)

MODEL = "qwen38-27b"


async def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[attr-defined]
    # Ollama also speaks the OpenAI API at /v1, so Browser Use's OpenAI class can use it.
    llm = ChatOpenAI(model=MODEL, base_url=f"{config.OLLAMA_BASE_URL}/v1", api_key="ollama")
    with serve() as site:
        # Browser Use 1.0 starts a CLOUD browser by default (it needs their API key, and your pages
        # would load on their servers). Browser("chromium") runs a local one, on this machine.
        agent = Agent(task=lesson.TASK.format(site=site), llm=llm, browser=Browser("chromium"))
        start = time.perf_counter()
        history = await agent.run(max_steps=15)
        seconds = time.perf_counter() - start
    answer = history.final_result() or ""
    print(f"--- Browser Use ({MODEL}): {seconds:.1f} s, {history.number_of_steps()} steps, "
          f"{lesson.score(answer)}/{len(lesson.FACTS)} facts ---")  # fmt: skip
    print(f"  answer: {answer[:300]!r}")


if __name__ == "__main__":
    asyncio.run(main())
