"""Lesson 14: multi-agent. A supervisor hands tasks to an explorer, a coder and a reviewer.

Owns: the three subagents, the supervisor, the single-agent baseline, and the token count.
Does not own: make_subagent_tool (agentkit.subagents) or the file tools (agentkit.tools.files).

Run:  uv run python lessons/14_multi_agent/main.py [model]
"""

import sys
import tempfile
import time
from pathlib import Path
from typing import Any

from langchain_core.messages import BaseMessage
from langchain_core.tools import BaseTool, tool

from agentkit import config
from agentkit.agent import build_agent
from agentkit.models import get_model
from agentkit.subagents import make_subagent_tool
from agentkit.tools.files import make_file_tools
from agentkit.tools.shell import run_command

PROJECT = {
    "shop/__init__.py": "",
    "shop/pricing.py": (
        "def final_price(price: float, discount: float) -> float:\n"
        "    reduced = price - price * discount\n"
        "    return round(reduced - price * discount, 2)\n"
    ),
    "shop/stock.py": "def in_stock(count: int) -> bool:\n    return count > 0\n",
    "tests/test_pricing.py": (
        "from shop.pricing import final_price\n\n\n"
        "def test_twenty_percent_off():\n"
        "    assert final_price(100.0, 0.2) == 80.0\n"
    ),
}
TASK = (
    "The test tests/test_pricing.py fails. Find the bug, fix it, and confirm that the tests pass."
)


def make_run_tests(root: Path) -> BaseTool:
    @tool
    def run_tests() -> str:
        """Run the project's tests (python -m pytest -q) and return the last lines."""
        out = run_command(f'"{sys.executable}" -m pytest -q', root)
        return "\n".join(out.splitlines()[-5:])

    return run_tests


def by_name(tools: list[BaseTool], *names: str) -> list[BaseTool]:
    return [t for t in tools if t.name in names]


def make_supervisor(model: Any, root: Path, log: list[list[BaseMessage]]) -> Any:
    files = make_file_tools(root)
    explorer = build_agent(
        model,
        by_name(files, "list_files", "search", "read_file"),
        system_prompt="You find code. Report the file, the line number and the exact line text.",
    )
    coder = build_agent(
        model,
        by_name(files, "read_file", "edit_file"),
        system_prompt="You change code with edit_file. Change only what the task says. Report it.",
    )
    reviewer = build_agent(
        model,
        [make_run_tests(root), *by_name(files, "read_file")],
        system_prompt="You run the tests and report pass or fail, with the failing test names.",
    )
    subagents = [
        make_subagent_tool(
            "explorer", "Finds where something is in the code.", explorer, log.append
        ),
        make_subagent_tool("coder", "Makes one exact code change.", coder, log.append),
        make_subagent_tool(
            "reviewer", "Runs the tests and reports the result.", reviewer, log.append
        ),
    ]
    return build_agent(
        model,
        subagents,
        system_prompt=(
            "You lead a small team. You cannot read or change files yourself. Give the explorer, "
            "the coder and the reviewer one clear task at a time, then report the result."
        ),
    )


def tokens(messages: list[BaseMessage]) -> tuple[int, int]:
    """(total input tokens, the largest input of one model call) for one agent's messages."""
    used = [(getattr(m, "usage_metadata", None) or {}).get("input_tokens", 0) for m in messages]
    return sum(used), max(used, default=0)


def make_project(root: Path) -> None:
    for path, text in PROJECT.items():
        (root / path).parent.mkdir(parents=True, exist_ok=True)
        (root / path).write_text(text, encoding="utf-8")


def main(argv: list[str]) -> None:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[attr-defined]
    model = get_model(argv[1] if len(argv) > 1 else config.LLM_MODEL, temperature=0)

    for mode in ("single", "team"):
        root = Path(tempfile.mkdtemp())
        make_project(root)
        log: list[list[BaseMessage]] = []
        if mode == "single":
            tools = [*make_file_tools(root), make_run_tests(root)]
            agent = build_agent(model, tools, system_prompt="You are a coding agent.")
        else:
            agent = make_supervisor(model, root, log)
        start = time.perf_counter()
        messages = agent.invoke({"messages": [("user", TASK)]})["messages"]
        seconds = time.perf_counter() - start

        lead_total, lead_peak = tokens(messages)
        sub = [tokens(run) for run in log]
        print(f"--- {mode}: {seconds:.1f} s ---")
        for m in messages[1:]:
            for call in getattr(m, "tool_calls", None) or []:
                print(f"  {call['name']}({str(call['args'])[:100]})")
        print(f"  lead agent: {lead_total} input tokens in total, largest call {lead_peak}")
        if sub:
            peak = max(s[1] for s in sub)
            print(f"  subagents: {[s[0] for s in sub]} input tokens, largest call {peak}")
        print(f"  answer: {str(messages[-1].content)[:200]}")
        print(f"  test now: {run_command(f'{sys.executable} -m pytest -q', root).splitlines()[-1]}")


if __name__ == "__main__":
    main(sys.argv)
