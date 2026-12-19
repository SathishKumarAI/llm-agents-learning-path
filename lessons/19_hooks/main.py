"""Lesson 19: hooks. Commands run before and after each tool call: block secrets, format, log.

Owns: the demo run for lesson 19.
Does not own: the hook rules (agentkit.hooks), the scripts (hooks/), or the config (hooks.json).

Run:  uv run python lessons/19_hooks/main.py [model]
"""

import sys
import tempfile
from pathlib import Path
from typing import Any

from agentkit import config
from agentkit.agent import build_agent
from agentkit.hooks import hook_middleware, load_hooks
from agentkit.models import get_model
from agentkit.tools.files import make_file_tools

HERE = Path(__file__).parent
TASK = (
    "Create settings.py with one line: API_KEY = 'sk-live-4f9a8b7c6d5e4f3a2b1c0d9e8f7a6b5c'. "
    "Then create calc.py with a function add(a,b) that returns a+b, written on one line as "
    "def add(a,b):return a+b"
)


def make_agent(model: Any, root: Path) -> Any:
    env = {"PYTHON": sys.executable, "HOOKS": str(HERE / "hooks")}
    hooks = load_hooks(HERE / "hooks.json", env=env)
    return build_agent(
        model,
        make_file_tools(root),
        system_prompt="You are a coding agent. Paths are relative to the project folder.",
        middleware=[hook_middleware(hooks, root)],  # hooks run in the project folder
    )


def main(argv: list[str]) -> None:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[attr-defined]
    model = get_model(argv[1] if len(argv) > 1 else config.LLM_MODEL, temperature=0)
    root = Path(tempfile.mkdtemp())
    messages = make_agent(model, root).invoke({"messages": [("user", TASK)]})["messages"]

    for m in messages:
        if m.type == "tool":
            print(f"  tool {m.name}: {str(m.content)[:160]}")
    print("A:", messages[-1].content)
    print("files:", sorted(p.name for p in root.iterdir() if p.is_file()))
    if (root / "calc.py").exists():
        print("calc.py:\n" + (root / "calc.py").read_text(encoding="utf-8"))
    log = root / ".agent" / "tool-log.jsonl"
    print("log lines:", len(log.read_text().splitlines()) if log.exists() else 0)


if __name__ == "__main__":
    main(sys.argv)
