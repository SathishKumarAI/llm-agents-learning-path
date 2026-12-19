"""Lesson 08: coding tools. An agent reads, searches and edits files to fix a bug.

Owns: the demo project and the demo run for lesson 08.
Does not own: the tools (agentkit/tools/files.py, agentkit/tools/shell.py).

Run:  uv run python lessons/08_coding_tools/main.py [model]
"""

import sys
import tempfile
from pathlib import Path

from agentkit import config
from agentkit.agent import build_agent
from agentkit.models import get_model
from agentkit.tools.files import make_file_tools
from agentkit.tools.shell import run_command

# A tiny project with one planted bug: the discount is subtracted twice.
PROJECT = {
    "shop/pricing.py": (
        "def final_price(price: float, discount: float) -> float:\n"
        '    """Price after a discount. discount is a fraction: 0.2 means 20% off."""\n'
        "    reduced = price - price * discount\n"
        "    return round(reduced - price * discount, 2)\n"
    ),
    "tests/test_pricing.py": (
        "from shop.pricing import final_price\n\n\n"
        "def test_twenty_percent_off():\n"
        "    assert final_price(100.0, 0.2) == 80.0\n"
    ),
    "shop/__init__.py": "",
}

TASK = (
    "The test tests/test_pricing.py fails. Find the bug in the shop package and fix it with "
    "edit_file. Change only the line that is wrong. Then say what you changed."
)
SYSTEM = (
    "You are a coding agent. Use list_files, search and read_file to look before you change "
    "anything. Use edit_file for small changes. Paths are relative to the project folder."
)


def make_project(root: Path) -> None:
    for path, text in PROJECT.items():
        (root / path).parent.mkdir(parents=True, exist_ok=True)
        (root / path).write_text(text, encoding="utf-8")


def check(root: Path) -> str:
    """Our code runs the test, not the model: the result must not depend on what the model says."""
    return run_command(f'"{sys.executable}" -m pytest -q tests', root).splitlines()[-1]


def main(argv: list[str]) -> None:
    model = get_model(argv[1] if len(argv) > 1 else config.LLM_MODEL, temperature=0)
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        make_project(root)
        print("before:", check(root))

        agent = build_agent(model, make_file_tools(root), system_prompt=SYSTEM)
        result = agent.invoke({"messages": [("user", TASK)]})
        for m in result["messages"][1:]:
            for call in getattr(m, "tool_calls", None) or []:
                print(f"  {call['name']}({call['args']})")
        print("agent says:", result["messages"][-1].content)
        print("after:", check(root))
        print("pricing.py now:")
        print((root / "shop/pricing.py").read_text(encoding="utf-8"))


if __name__ == "__main__":
    main(sys.argv)
