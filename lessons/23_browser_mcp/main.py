"""Lesson 23: the browser through MCP. One task: our tools, Playwright MCP and DevTools MCP.

Owns: the comparison run for lesson 23.
Does not own: our browser tools (agentkit.tools.browser) or the MCP servers (mcp.json).

Run:  uv run python lessons/23_browser_mcp/main.py [model]
      Needs npx (Node) and Chrome (for chrome-devtools-mcp).
"""

import asyncio
import os
import sys
import time
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

from agentkit import config
from agentkit.agent import build_agent
from agentkit.mcp import load_mcp_config, mcp_tools
from agentkit.models import get_model
from agentkit.practice_site import serve
from agentkit.tools.browser import Browser, make_browser_tools

CONFIG = Path(__file__).with_name("mcp.json")
# Each tool's schema is sent with every model call, so fewer tools cost fewer tokens.
PLAYWRIGHT_KEEP = {
    "playwright_browser_navigate",
    "playwright_browser_snapshot",
    "playwright_browser_click",
    "playwright_browser_type",
}
SYSTEM = (
    "You use a web browser through tools. Open the page, read the snapshot, act on elements by "
    "their uid or ref from the latest snapshot, then answer briefly."
)
TASK = "On {site}/products.html, what is the price of the Volt Cargo? Then open {site}/order-status.html and find the status of order 13."  # noqa: E501


def score(answer: str) -> str:
    return f"price {'3150' in answer}, status {'out for delivery' in answer.lower()}"


async def run(name: str, model: Any, tools: list, site: str) -> None:
    agent = build_agent(model, tools, system_prompt=SYSTEM)
    start = time.perf_counter()
    messages = (await agent.ainvoke({"messages": [("user", TASK.format(site=site))]}))["messages"]
    seconds = time.perf_counter() - start
    calls = [c["name"] for m in messages for c in getattr(m, "tool_calls", None) or []]
    snapshot = next(
        (m for m in messages if m.type == "tool" and "snapshot" in (m.name or "")), None
    )
    tokens = sum(
        (getattr(m, "usage_metadata", None) or {}).get("input_tokens", 0) for m in messages
    )
    print(f"--- {name}: {len(tools)} tools, {seconds:.1f} s, {tokens} input tokens ---")
    print(f"  calls: {calls}")
    if snapshot is not None:
        print(f"  one snapshot: {len(str(snapshot.content))} characters")
    print(f"  answer: {score(str(messages[-1].content))}: {str(messages[-1].content)[:120]!r}")


async def main(argv: list[str]) -> None:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[attr-defined]
    model = get_model(argv[1] if len(argv) > 1 else config.LLM_MODEL, temperature=0)
    with serve() as site:
        browser = Browser(allow={urlsplit(site).netloc})
        try:
            await run("our tools (lesson 22)", model, make_browser_tools(browser), site)
        finally:
            browser.close()
        servers = load_mcp_config(CONFIG, env={**os.environ, "SITE_ORIGIN": site})
        for name in servers:
            async with mcp_tools({name: servers[name]}) as tools:
                await run(f"{name} MCP", model, tools, site)
                if name == "playwright":  # the same server, with only the 4 tools the task needs
                    kept = [t for t in tools if t.name in PLAYWRIGHT_KEEP]
                    await run("playwright MCP, 4 tools kept", model, kept, site)


if __name__ == "__main__":
    asyncio.run(main(sys.argv))
