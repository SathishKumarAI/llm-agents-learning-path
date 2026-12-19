"""Lesson 16: your own MCP server. Our agent uses the shop through MCP, like any other client would.

Owns: the demo run for lesson 16.
Does not own: the server (mcp_servers/shop_server.py) or the client (agentkit.mcp).

Run:  uv run python lessons/16_mcp_server/main.py [model]
"""

import asyncio
import sys
from pathlib import Path

from langchain_mcp_adapters.client import MultiServerMCPClient

from agentkit import config
from agentkit.agent import build_agent
from agentkit.mcp import mcp_tools
from agentkit.models import get_model

ROOT = Path(__file__).resolve().parents[2]
SHOP = {
    "shop": {
        "command": sys.executable,
        "args": [str(ROOT / "mcp_servers" / "shop_server.py")],
        "transport": "stdio",
    }
}


async def what_the_server_offers() -> dict[str, list[str]]:
    """Tools, resources and prompts, as any MCP client sees them."""
    async with MultiServerMCPClient(SHOP).session("shop") as s:  # type: ignore[arg-type]
        return {
            "tools": [t.name for t in (await s.list_tools()).tools],
            "resources": [str(r.uri) for r in (await s.list_resources()).resources],
            "templates": [
                t.uriTemplate for t in (await s.list_resource_templates()).resourceTemplates
            ],
            "prompts": [p.name for p in (await s.list_prompts()).prompts],
        }


async def main(argv: list[str]) -> None:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[attr-defined]
    print("--- Step 1: what our server offers ---")
    for kind, names in (await what_the_server_offers()).items():
        print(f"  {kind}: {names}")

    print("--- Step 2: our agent uses our server ---")
    model = get_model(argv[1] if len(argv) > 1 else config.LLM_MODEL, temperature=0)
    async with mcp_tools(SHOP) as tools:
        agent = build_agent(model, tools, system_prompt="Call shop_list_tables, then shop_query.")
        for question in [
            "Which city has the most customers?",
            "Delete every closed ticket.",
        ]:
            result = await agent.ainvoke({"messages": [("user", question)]})
            calls = [
                c["name"] for m in result["messages"] for c in getattr(m, "tool_calls", []) or []
            ]
            print(f"  Q: {question}\n    tools: {calls}\n    A: {result['messages'][-1].content}")


if __name__ == "__main__":
    asyncio.run(main(sys.argv))
