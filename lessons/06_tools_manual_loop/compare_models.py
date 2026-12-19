"""Lesson 06, part 2: which local model calls tools well? Run 6 tasks with known answers.

Owns: the task list and the scoring for the model comparison.
Does not own: the agent loop (main.py run_agent).

Run:  uv run python lessons/06_tools_manual_loop/compare_models.py <model> [<model> ...]
Example models: ollama:llama3.1:8b ollama:gpt-oss:20b
"""

import importlib.util
import re
import sys
import time
from collections.abc import Callable
from pathlib import Path

from agentkit.models import get_model

_spec = importlib.util.spec_from_file_location("lesson06_main", Path(__file__).with_name("main.py"))
assert _spec and _spec.loader
lesson = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(lesson)


def has_number(expected: str) -> Callable[[str], bool]:
    return lambda answer: expected in answer.replace(",", "")


def says_unknown(answer: str) -> bool:
    # The tool knows no Atlantis, so a correct answer gives no population figure.
    return not re.search(r"\d{4,}", answer.replace(",", ""))


# (question, check of the final answer, does the task need a tool?)
TASKS: list[tuple[str, Callable[[str], bool], bool]] = [
    ("What is the population of Avalon plus Brightwater?", has_number("360660"), True),
    ("What is 17.5% of the population of Cedar Falls?", has_number("210857.5"), True),
    ("Which city has more people, Brightwater or Avalon?", lambda a: "Avalon" in a, True),
    ("What is 1234 * 5678?", has_number("7006652"), True),
    ("What is the population of Atlantis in the database?", says_unknown, True),
    ("What is the capital of France?", lambda a: "Paris" in a, False),
]


def score(model_name: str) -> dict:
    model = get_model(model_name, temperature=0)
    model.invoke("Say ok.")  # warm-up, not timed
    correct = tool_calls = unneeded = crashed = 0
    start = time.perf_counter()
    for question, check, needs_tool in TASKS:
        try:
            answer, messages = lesson.run_agent(model, question)
        except Exception:  # step limit or a provider error: the task fails
            crashed += 1
            continue
        calls = sum(len(getattr(m, "tool_calls", []) or []) for m in messages)
        tool_calls += calls
        unneeded += int(calls > 0 and not needs_tool)
        correct += int(check(answer))
    return {
        "model": model_name,
        "correct": f"{correct}/{len(TASKS)}",
        "tool_calls": tool_calls,
        "unneeded": unneeded,
        "crashed": crashed,
        "seconds": round(time.perf_counter() - start, 1),
    }


def main(argv: list[str]) -> None:
    rows = [score(name) for name in argv[1:] or ["ollama:llama3.1:8b"]]
    keys = list(rows[0])
    print("| " + " | ".join(keys) + " |")
    print("|" + "---|" * len(keys))
    for row in rows:
        print("| " + " | ".join(str(row[k]) for k in keys) + " |")


if __name__ == "__main__":
    main(sys.argv)
