import asyncio
import json
import shutil
from pathlib import Path

import agent_cli.app as cli
from agent_cli.app import AgentApp
from agent_cli.settings import load_policy
from agent_cli.widgets import ToolPanel
from agentkit import config
from agentkit.testing import fake_model, tool_call

LESSONS = Path(__file__).parents[3] / "lessons"
PLUGIN = LESSONS / "20_plugins" / "plugins" / "warranty-desk"
SKILL = LESSONS / "18_skills" / "skills" / "refund-calculator"


def drive(root, monkeypatch, model, *lines):
    """The app as main() builds it (extensions, factory), with a scripted model, in memory."""
    monkeypatch.setattr(cli, "get_model", lambda *a, **k: model)
    policy = load_policy(root)
    app = AgentApp(
        None,
        "fake",
        policy,
        root,
        factory=lambda name, saver, ext: cli.make_agent(name, root, policy, saver, ext),
    )

    async def go():
        async with app.run_test() as pilot:
            for line in lines:
                await pilot.click("#prompt")
                await pilot.press(*line, "enter")
                await app.workers.wait_for_complete()
                await pilot.pause()
            notes = [str(w.render()) for w in app.query(".notice, .error")]
            panels = [(p.title, str(p.result.render())) for p in app.query(ToolPanel)]
            return app, notes, panels

    return asyncio.run(go())


def test_skills_lists_the_project_skills(tmp_path, monkeypatch):
    shutil.copytree(SKILL, tmp_path / config.CLI_HOME / "skills" / SKILL.name)
    _, notes, _ = drive(tmp_path, monkeypatch, fake_model(), "/skills")
    assert (
        notes[-1].startswith("Skills") and "- refund-calculator: Work out the refund" in notes[-1]
    )


def test_a_plugin_is_installed_disabled_then_enabled_with_its_skill_and_server(
    tmp_path, monkeypatch
):
    app, notes, _ = drive(
        tmp_path,
        monkeypatch,
        fake_model(),
        f"/plugin install {PLUGIN}",
        "/plugin",
        "/plugin enable warranty-desk",
        "/skills",
        "/mcp",
    )
    assert notes[0].startswith("Installed, NOT enabled. It would run:")
    assert "hook PreToolUse" in notes[0] and "MCP server warranty" in notes[0]  # the review
    assert notes[1] == "Plugins:\n- warranty-desk (disabled)"
    assert "warranty-claim" in notes[3]
    assert "- warranty: 2 tools: warranty_years, warranty_file_claim" in notes[4]


def test_a_broken_mcp_server_is_reported_and_the_app_goes_on(tmp_path, monkeypatch):
    servers = {"mcpServers": {"broken": {"command": "no-such-program-lesson-33"}}}
    (tmp_path / config.MCP_CONFIG_FILE).write_text(json.dumps(servers), encoding="utf-8")
    _, notes, _ = drive(tmp_path, monkeypatch, fake_model("Still here."), "/mcp", "hello")
    assert any(n.startswith("MCP server broken did not start:") for n in notes)
    assert "- broken: did not start" in notes[-1]


def test_browser_on_gives_the_agent_browser_tools_and_off_removes_them(tmp_path, monkeypatch):
    model = fake_model(tool_call("browser_snapshot", {}, "c1"), "Seen.")
    app, notes, panels = drive(tmp_path, monkeypatch, model, "/browser on", "look", "/browser off")
    assert notes[0].startswith("Browser on") and notes[-1] == "Browser off."
    assert panels[0][0].startswith("ok browser_snapshot")  # ran with no question: it only reads
    assert app.policy is not None
    assert "browser_snapshot" not in app.policy.allow_tools  # off takes the read rule away
    assert app.ext.browser is None
