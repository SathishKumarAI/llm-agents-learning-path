import asyncio
import importlib.util
from pathlib import Path

from agentkit.agent import build_agent
from agentkit.mcp import mcp_tools
from agentkit.testing import fake_model, tool_call

# Lessons are folders, not packages, so load main.py by its path.
_spec = importlib.util.spec_from_file_location("lesson16_main", Path(__file__).with_name("main.py"))
assert _spec and _spec.loader
lesson = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(lesson)


def test_the_server_offers_two_tools_two_resources_and_one_prompt():
    offer = asyncio.run(lesson.what_the_server_offers())
    assert offer == {
        "tools": ["list_tables", "query"],
        "resources": ["handbook://index"],
        "templates": ["handbook://{name}"],
        "prompts": ["answer_customer"],
    }


def test_an_agent_reaches_the_shop_data_through_mcp():
    async def ask():
        async with mcp_tools(lesson.SHOP) as tools:
            sql = "SELECT city FROM customers GROUP BY city ORDER BY COUNT(*) DESC LIMIT 1"
            agent = build_agent(fake_model(tool_call("shop_query", {"sql": sql}), "Avalon."), tools)
            result = await agent.ainvoke({"messages": [("user", "top city?")]})
            return str(result["messages"][2].content)

    assert "Avalon" in asyncio.run(ask())
