import json
import sys
from pathlib import Path

import pytest

from agentkit.plugins import PluginRegistry, load_plugin, merge

ECHO = Path(__file__).with_name("fixtures") / "echo_server.py"


def make_plugin(root: Path, name: str = "demo", version: str = "1.0.0") -> Path:
    folder = root / name
    (folder / ".claude-plugin").mkdir(parents=True)
    manifest = {"name": name, "version": version, "description": f"The {name} plugin."}
    (folder / ".claude-plugin" / "plugin.json").write_text(json.dumps(manifest), encoding="utf-8")
    (folder / "skills" / f"{name}-skill").mkdir(parents=True)
    (folder / "skills" / f"{name}-skill" / "SKILL.md").write_text(
        f"---\nname: {name}-skill\ndescription: Use for {name}.\n---\n\nSteps.\n", encoding="utf-8"
    )
    (folder / "hooks").mkdir()
    command = '"${PYTHON}" "${CLAUDE_PLUGIN_ROOT}/hooks/check.py"'
    hook = {"type": "command", "command": command}
    hooks = {"hooks": {"PreToolUse": [{"matcher": "", "hooks": [hook]}]}}
    (folder / "hooks" / "hooks.json").write_text(json.dumps(hooks), encoding="utf-8")
    servers = {"mcpServers": {"echo": {"command": sys.executable, "args": [str(ECHO)]}}}
    (folder / ".mcp.json").write_text(json.dumps(servers), encoding="utf-8")
    return folder


ENV = {"PYTHON": "python3"}


def test_load_plugin_reads_the_manifest_skills_hooks_and_servers(tmp_path):
    plugin = load_plugin(make_plugin(tmp_path), env=ENV)
    assert (plugin.name, plugin.version) == ("demo", "1.0.0")
    assert [s.name for s in plugin.skills] == ["demo-skill"]
    assert list(plugin.servers) == ["echo"]
    command = plugin.hooks["PreToolUse"][0]["hooks"][0]["command"]
    assert str(tmp_path / "demo") in command  # ${CLAUDE_PLUGIN_ROOT} is the plugin folder


def test_a_plugin_without_a_manifest_is_refused(tmp_path):
    (tmp_path / "empty").mkdir()
    with pytest.raises(FileNotFoundError, match="no .claude-plugin/plugin.json"):
        load_plugin(tmp_path / "empty")


def test_a_manifest_name_that_does_not_match_the_folder_is_refused(tmp_path):
    folder = make_plugin(tmp_path, "demo")
    folder.rename(tmp_path / "other")
    with pytest.raises(ValueError, match="name 'demo' does not match the folder 'other'"):
        load_plugin(tmp_path / "other", env=ENV)


def test_review_lists_every_command_the_plugin_would_run(tmp_path):
    plugin = load_plugin(make_plugin(tmp_path), env=ENV)
    review = plugin.review()
    assert "hook PreToolUse:" in review and "check.py" in review
    assert f"MCP server echo: {sys.executable}" in review


def test_install_copies_the_plugin_and_leaves_it_disabled(tmp_path):
    registry = PluginRegistry(tmp_path / "agent")
    name = registry.install(make_plugin(tmp_path / "src"), env=ENV)
    assert name == "demo"
    assert (tmp_path / "agent" / "plugins" / "demo" / ".claude-plugin" / "plugin.json").exists()
    assert registry.enabled(env=ENV) == []


def test_enable_and_disable_are_saved(tmp_path):
    registry = PluginRegistry(tmp_path / "agent")
    registry.install(make_plugin(tmp_path / "src"), env=ENV)
    registry.enable("demo")
    assert [p.name for p in PluginRegistry(tmp_path / "agent").enabled(env=ENV)] == ["demo"]
    registry.disable("demo")
    assert PluginRegistry(tmp_path / "agent").enabled(env=ENV) == []


def test_enable_refuses_a_plugin_that_is_not_installed(tmp_path):
    with pytest.raises(KeyError, match="not installed"):
        PluginRegistry(tmp_path / "agent").enable("ghost")


def test_install_refuses_to_overwrite_an_installed_plugin(tmp_path):
    registry = PluginRegistry(tmp_path / "agent")
    registry.install(make_plugin(tmp_path / "src"), env=ENV)
    with pytest.raises(FileExistsError, match="already installed"):
        registry.install(tmp_path / "src" / "demo", env=ENV)


def test_merge_joins_skills_hooks_and_servers_and_refuses_a_server_name_clash(tmp_path):
    a = load_plugin(make_plugin(tmp_path / "a", "alpha"), env=ENV)
    b = load_plugin(make_plugin(tmp_path / "b", "beta"), env=ENV)
    with pytest.raises(ValueError, match="server 'echo' is in both"):
        merge([a, b])
    b.servers = {"echo2": b.servers["echo"]}
    skills, hooks, servers = merge([a, b])
    assert [s.name for s in skills] == ["alpha-skill", "beta-skill"]
    assert len(hooks["PreToolUse"]) == 2
    assert sorted(servers) == ["echo", "echo2"]
