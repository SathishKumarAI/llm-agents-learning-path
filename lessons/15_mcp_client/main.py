"""Lesson 15: MCP client. Use the tools of an MCP server (the official time server) in an agent.

Owns: the server list and the demo run for lesson 15.
Does not own: opening sessions and loading tools (agentkit.mcp).

Run:  uv run python lessons/15_mcp_client/main.py [model]
      Needs uvx (comes with uv). The first run downloads mcp-server-time.
"""

import asyncio
import sys
import time

from langchain_mcp_adapters.client import MultiServerMCPClient

from agentkit import config
from agentkit.agent import build_agent
from agentkit.mcp import mcp_tools
from agentkit.models import get_model

# One MCP server, started as a child process that talks over stdin and stdout.
SERVERS = {
    "time": {
        "command": "uvx",
        "args": ["mcp-server-time", "--local-timezone=UTC"],
        "transport": "stdio",
    }
}
QUESTION = "What time is it now in Kolkata and in New York? How many hours apart are they?"


async def session_cost(servers: dict, args: dict) -> tuple[float, float]:
    """Seconds for one call of the first tool: with a new session, and with one open session."""
    fresh = (await MultiServerMCPClient(servers).get_tools())[0]
    start = time.perf_counter()
    await fresh.ainvoke(args)
    new_session = time.perf_counter() - start
    async with mcp_tools(servers) as tools:
        await tools[0].ainvoke(args)  # warm-up
        start = time.perf_counter()
        await tools[0].ainvoke(args)
        open_session = time.perf_counter() - start
    return new_session, open_session


async def main(argv: list[str]) -> None:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[attr-defined]
    model = get_model(argv[1] if len(argv) > 1 else config.LLM_MODEL, temperature=0)

    async with mcp_tools(SERVERS) as tools:
        print("--- Step 1: the tools that the server offers ---")
        for t in tools:
            print(f"  {t.name}: {t.description.splitlines()[0]}")

        print("--- Step 2: an agent uses them (MCP tools are async: use ainvoke) ---")
        agent = build_agent(model, tools, system_prompt="Use the time tools. Answer briefly.")
        result = await agent.ainvoke({"messages": [("user", QUESTION)]})
        for m in result["messages"]:
            for call in getattr(m, "tool_calls", None) or []:
                print(f"  {call['name']}({call['args']})")
        print("  A:", result["messages"][-1].content)

    print("--- Step 3: what a session costs ---")
    new_session, open_session = await session_cost(SERVERS, {"timezone": "UTC"})
    print(f"  new session: {new_session:.2f} s, open session: {open_session * 1000:.1f} ms")


if __name__ == "__main__":
    asyncio.run(main(sys.argv))
