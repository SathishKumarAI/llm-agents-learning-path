import asyncio
import importlib.util
from pathlib import Path

from agentkit.mcp import load_mcp_config, mcp_tools

# Lessons are folders, not packages, so load main.py by its path.
_spec = importlib.util.spec_from_file_location("lesson17_main", Path(__file__).with_name("main.py"))
assert _spec and _spec.loader
lesson = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(lesson)


def test_the_config_links_three_stdio_servers_run_from_the_repo_root():
    connections = load_mcp_config(lesson.CONFIG, cwd=lesson.ROOT)
    assert sorted(connections) == ["files", "shop", "time"]
    assert {c["transport"] for c in connections.values()} == {"stdio"}
    assert {c["cwd"] for c in connections.values()} == {str(lesson.ROOT)}


def test_the_time_zone_comes_from_the_environment_with_utc_as_default():
    args = load_mcp_config(lesson.CONFIG, env={}, cwd=lesson.ROOT)["time"]["args"]
    assert "--local-timezone=UTC" in args
    args = load_mcp_config(lesson.CONFIG, env={"TIMEZONE": "Asia/Kolkata"}, cwd=lesson.ROOT)
    assert "--local-timezone=Asia/Kolkata" in args["time"]["args"]


def test_every_kept_tool_belongs_to_a_linked_server():
    servers = set(load_mcp_config(lesson.CONFIG, cwd=lesson.ROOT))
    assert {name.split("_", 1)[0] for name in lesson.KEEP} <= servers


def test_the_shop_entry_from_the_file_starts_and_offers_its_tools():
    # Only the shop entry: uvx and npx would download servers, which a CI run should not need.
    shop = {"shop": load_mcp_config(lesson.CONFIG, cwd=lesson.ROOT)["shop"]}

    async def names():
        async with mcp_tools(shop) as tools:
            return sorted(t.name for t in tools)

    assert asyncio.run(names()) == ["shop_list_tables", "shop_query"]
