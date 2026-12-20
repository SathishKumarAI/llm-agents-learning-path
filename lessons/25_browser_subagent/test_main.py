import importlib.util
from pathlib import Path

import pytest
from langchain_core.messages import AIMessage, HumanMessage

# Lessons are folders, not packages, so load main.py by its path.
_spec = importlib.util.spec_from_file_location("lesson25_main", Path(__file__).with_name("main.py"))
assert _spec and _spec.loader
lesson = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(lesson)

FULL = (
    "Volt Commuter 2380, Volt Cargo 3150. Order 7: Shipped on 2026-05-20. "
    "Order 13: Out for delivery. Order 15: Being packed."
)


@pytest.mark.parametrize(
    ("answer", "facts"),
    [
        (FULL, 5),
        ("Volt Commuter 2,380 and Volt Cargo 3,150", 2),  # thousands commas: the first judge missed
        ("Order 7: Shipped (2026-05-20)", 1),  # the lead's rewording: the second judge missed
        ("Order 7 shipped", 0),  # no date: not the full fact
    ],
)
def test_score_counts_each_fact_by_its_parts(answer, facts):
    assert lesson.score(answer) == facts


def test_tokens_gives_the_total_and_the_largest_call():
    def used(n: int) -> AIMessage:
        usage = {"input_tokens": n, "output_tokens": 1, "total_tokens": n + 1}
        return AIMessage("x", usage_metadata=usage)

    assert lesson.tokens([HumanMessage("q"), used(700), used(1100)]) == (1800, 1100)
