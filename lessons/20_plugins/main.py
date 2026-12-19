"""Lesson 20: plugins. Install, review, enable and use a plugin: a skill, tools and a hook.

Owns: the demo run for lesson 20.
Does not own: the plugin format and registry (agentkit.plugins) or the plugin (plugins/).

Run:  uv run python lessons/20_plugins/main.py [model]
"""

import asyncio
import sys
import tempfile
import textwrap
from pathlib import Path
from typing import Any

from agentkit import config
from agentkit.agent import build_agent
from agentkit.hooks import hook_middleware
from agentkit.mcp import mcp_tools
from agentkit.models import get_model
from agentkit.plugins import PluginRegistry, load_plugin, merge
from agentkit.skills import make_skill_tools, skills_prompt

SOURCE = Path(__file__).with_name("plugins") / "warranty-desk"
ENV = {"PYTHON": sys.executable}  # plugin commands use ${PYTHON}: this Python has the mcp package
QUESTIONS = [
    "Order 7: my Volt Commuter battery is 2 years old and keeps only 45% of its capacity. "
    "Please file a warranty claim. I do not have a photo yet.",
    "Here is the photo: battery-order7.jpg. Please file the claim now.",
]


async def ask_all(model: Any, registry: PluginRegistry, home: Path) -> None:
    skills, hooks, servers = merge(registry.enabled(env=ENV))
    async with mcp_tools(servers) as tools:
        agent = build_agent(
            model,
            [*tools, *make_skill_tools(skills)],
            system_prompt="You are a support agent for Brightwater Bikes.\n\n"
            + skills_prompt(skills),
            middleware=[hook_middleware(hooks, home)],
        )
        history: list = []
        for question in QUESTIONS:
            history.append(("user", question))
            messages = (await agent.ainvoke({"messages": history}))["messages"]
            history = list(messages)
            for m in messages[-6:]:
                if m.type == "tool":
                    print(f"    tool {m.name}: {str(m.content)[:110]}")
            print(f"  Q: {question}\n  A: {messages[-1].content}\n")


async def main(argv: list[str]) -> None:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[attr-defined]
    model = get_model(argv[1] if len(argv) > 1 else config.LLM_MODEL, temperature=0)
    home = Path(tempfile.mkdtemp())  # the agent's own folder, like ~/.claude
    registry = PluginRegistry(home)

    print("--- Step 1: install. The plugin is copied in, but not enabled ---")
    name = registry.install(SOURCE, env=ENV)
    print("  enabled:", [p.name for p in registry.enabled(env=ENV)])

    print("--- Step 2: review every command it would run, then enable ---")
    review = load_plugin(home / "plugins" / name, env=ENV).review()
    print(textwrap.indent(review, "  "))
    registry.enable(name)

    print("--- Step 3: use it ---")
    await ask_all(model, registry, home)

    print("--- Step 4: disable. Its skill, tools and hook are gone ---")
    registry.disable(name)
    skills, hooks, servers = merge(registry.enabled(env=ENV))
    print(f"  skills {len(skills)}, hook events {len(hooks)}, MCP servers {len(servers)}")


if __name__ == "__main__":
    asyncio.run(main(sys.argv))
