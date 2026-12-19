"""Lesson 17: MCP links. One config file starts three MCP servers; the agent uses all of them.

Owns: the tool allow list and the demo run for lesson 17.
Does not own: the config format (agentkit.mcp.load_mcp_config) or the servers.

Run:  uv run python lessons/17_mcp_links/main.py [model]
      Needs uv, uvx and npx (Node) on PATH.
"""

import asyncio
import sys
from collections import Counter
from pathlib import Path

from agentkit import config
from agentkit.agent import build_agent
from agentkit.mcp import load_mcp_config, mcp_tools
from agentkit.models import get_model
from agentkit.permissions import default_policy

ROOT = Path(__file__).resolve().parents[2]
CONFIG = Path(__file__).with_name("mcp.json")

# A linked server can bring tools you did not ask for. Keep only what this agent needs.
KEEP = {
    "shop_list_tables",
    "shop_query",
    "time_get_current_time",
    "files_list_directory",
    "files_read_text_file",
}
QUESTION = (
    "Which city has the most customers? List the files in the handbook folder. "
    "And what is the current time in UTC?"
)


async def main(argv: list[str]) -> None:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[attr-defined]
    connections = load_mcp_config(CONFIG, cwd=ROOT)  # paths in the file are from the repo root
    print("--- Step 1: the servers in", CONFIG.name, "---")
    for name, spec in connections.items():
        print(f"  {name}: {spec['command']} {' '.join(spec['args'])}")

    async with mcp_tools(connections) as tools:
        print("--- Step 2: what the servers offer ---")
        counts = Counter(t.name.split("_", 1)[0] for t in tools)
        print(f"  {dict(counts)} = {len(tools)} tools")
        dropped = sorted(t.name for t in tools if t.name not in KEEP)
        policy = default_policy()
        risky = [n for n in dropped if any(w in n for w in ("write", "delete", "move", "edit"))]
        print(f"  dropped {len(dropped)}, for example {risky[:4]}")
        print(f"  if kept, the policy would say: {policy.decide(risky[0], {})}")

        print("--- Step 3: one question, three servers ---")
        model = get_model(argv[1] if len(argv) > 1 else config.LLM_MODEL, temperature=0)
        kept = [t for t in tools if t.name in KEEP]
        agent = build_agent(
            model,
            kept,
            system_prompt="Use the tools. The handbook folder is the allowed directory of files_*.",
        )
        result = await agent.ainvoke({"messages": [("user", QUESTION)]})
        calls = [c["name"] for m in result["messages"] for c in getattr(m, "tool_calls", []) or []]
        print("  tools used:", calls)
        print("  A:", result["messages"][-1].content)


if __name__ == "__main__":
    asyncio.run(main(sys.argv))
