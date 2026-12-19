import asyncio
import importlib.util
from pathlib import Path

from agentkit.agent import build_agent
from agentkit.hooks import hook_middleware
from agentkit.mcp import mcp_tools
from agentkit.plugins import PluginRegistry, load_plugin, merge
from agentkit.testing import fake_model, tool_call

# Lessons are folders, not packages, so load main.py by its path.
_spec = importlib.util.spec_from_file_location("lesson20_main", Path(__file__).with_name("main.py"))
assert _spec and _spec.loader
lesson = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(lesson)


def test_the_sample_plugin_loads_with_one_skill_one_hook_and_one_server():
    plugin = load_plugin(lesson.SOURCE, env=lesson.ENV)
    assert (plugin.name, plugin.version) == ("warranty-desk", "1.0.0")
    assert [s.name for s in plugin.skills] == ["warranty-claim"]
    assert list(plugin.hooks) == ["PreToolUse"]
    assert list(plugin.servers) == ["warranty"]


def test_review_shows_the_hook_script_and_the_server_script():
    review = load_plugin(lesson.SOURCE, env=lesson.ENV).review()
    assert "require_photo.py" in review and "warranty_server.py" in review


def claim(photo: str):
    """An async agent with the plugin enabled; the model files one claim."""
    args = {"order_id": 7, "part": "battery", "photo": photo}

    async def run(home: Path):
        registry = PluginRegistry(home)
        registry.enable(registry.install(lesson.SOURCE, env=lesson.ENV))
        skills, hooks, servers = merge(registry.enabled(env=lesson.ENV))
        async with mcp_tools(servers) as tools:
            agent = build_agent(
                fake_model(tool_call("warranty_file_claim", args), "done"),
                tools,
                middleware=[hook_middleware(hooks, home)],
            )
            return (await agent.ainvoke({"messages": [("user", "file it")]}))["messages"][2]

    return run


def test_a_claim_with_no_photo_is_blocked_by_the_plugin_hook(tmp_path):
    message = asyncio.run(claim("")(tmp_path))
    assert "Blocked by hook: A warranty claim needs a photo" in message.content


def test_a_claim_with_a_photo_reaches_the_plugin_server(tmp_path):
    message = asyncio.run(claim("battery.jpg")(tmp_path))
    assert "claim 1001 filed for order 7" in str(message.content)


def test_a_disabled_plugin_adds_nothing(tmp_path):
    registry = PluginRegistry(tmp_path)
    registry.install(lesson.SOURCE, env=lesson.ENV)
    assert merge(registry.enabled(env=lesson.ENV)) == ([], {}, {})
