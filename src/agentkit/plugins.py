"""Plugins: one folder that bundles skills, hooks and MCP servers (Claude Code's plugin layout).

Owns: load_plugin() and review(), the install/enable/disable registry, and merge().
Does not own: the formats of skills, hooks or .mcp.json (skills.py, hooks.py, mcp.py).

Layout of a plugin folder:
    .claude-plugin/plugin.json    {"name", "version", "description"}
    skills/<name>/SKILL.md        optional
    hooks/hooks.json              optional
    .mcp.json                     optional; the only way a plugin adds tools
"""

import json
import os
import shutil
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from agentkit.hooks import load_hooks
from agentkit.mcp import load_mcp_config
from agentkit.skills import Skill, discover_skills


@dataclass
class Plugin:
    name: str
    version: str
    description: str
    root: Path
    skills: list[Skill] = field(default_factory=list)
    hooks: dict[str, Any] = field(default_factory=dict)
    servers: dict[str, dict[str, Any]] = field(default_factory=dict)

    def review(self) -> str:
        """Every command this plugin would run. Show it to the person before they enable it."""
        lines = [f"{self.name} {self.version}: {self.description}"]
        for event, groups in self.hooks.items():
            for group in groups:
                lines += [f"  hook {event}: {h['command']}" for h in group.get("hooks", [])]
        for name, spec in self.servers.items():
            target = spec.get("url") or " ".join([spec["command"], *spec.get("args", [])])
            lines.append(f"  MCP server {name}: {target}")
        lines += [f"  skill {s.name}: {s.description}" for s in self.skills]
        return "\n".join(lines)


def load_plugin(folder: Path, env: Mapping[str, str] | None = None) -> Plugin:
    manifest_path = folder / ".claude-plugin" / "plugin.json"
    if not manifest_path.is_file():
        raise FileNotFoundError(f"{folder.name}: no .claude-plugin/plugin.json")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    name = manifest.get("name")
    if name != folder.name:
        raise ValueError(f"{folder.name}: name {name!r} does not match the folder {folder.name!r}")
    # ${CLAUDE_PLUGIN_ROOT} in hooks and .mcp.json is this folder, as in Claude Code.
    env = {**(os.environ if env is None else env), "CLAUDE_PLUGIN_ROOT": str(folder.resolve())}
    hooks_file, mcp_file = folder / "hooks" / "hooks.json", folder / ".mcp.json"
    return Plugin(
        name=manifest["name"],
        version=str(manifest.get("version", "0.0.0")),
        description=manifest.get("description", ""),
        root=folder,
        skills=discover_skills(folder / "skills") if (folder / "skills").is_dir() else [],
        hooks=load_hooks(hooks_file, env=env) if hooks_file.is_file() else {},
        servers=load_mcp_config(mcp_file, env=env, cwd=folder) if mcp_file.is_file() else {},
    )


class PluginRegistry:
    """Plugins installed under <home>/plugins/, and which are enabled, in <home>/plugins.json."""

    def __init__(self, home: Path):
        self.folder = home / "plugins"
        self.state = home / "plugins.json"

    def _enabled_names(self) -> list[str]:
        if not self.state.is_file():
            return []
        return json.loads(self.state.read_text(encoding="utf-8")).get("enabled", [])

    def _save(self, names: list[str]) -> None:
        self.state.parent.mkdir(parents=True, exist_ok=True)
        self.state.write_text(
            json.dumps({"enabled": sorted(set(names))}, indent=2), encoding="utf-8"
        )

    def install(self, source: Path, env: Mapping[str, str] | None = None) -> str:
        """Copy a plugin folder in. It stays disabled until enable(): review it first."""
        plugin = load_plugin(source, env=env)  # refuse a bad plugin before copying anything
        target = self.folder / plugin.name
        if target.exists():
            raise FileExistsError(f"plugin {plugin.name!r} is already installed")
        shutil.copytree(source, target)
        return plugin.name

    def enable(self, name: str) -> None:
        if not (self.folder / name).is_dir():
            raise KeyError(f"plugin {name!r} is not installed")
        self._save([*self._enabled_names(), name])

    def disable(self, name: str) -> None:
        self._save([n for n in self._enabled_names() if n != name])

    def enabled(self, env: Mapping[str, str] | None = None) -> list[Plugin]:
        return [load_plugin(self.folder / n, env=env) for n in self._enabled_names()]


def merge(plugins: list[Plugin]) -> tuple[list[Skill], dict[str, Any], dict[str, dict[str, Any]]]:
    """All skills, hooks and MCP servers of these plugins. Two servers with one name are refused."""
    skills: list[Skill] = []
    hooks: dict[str, list[Any]] = {}
    servers: dict[str, dict[str, Any]] = {}
    for plugin in plugins:
        skills += plugin.skills
        for event, groups in plugin.hooks.items():
            hooks.setdefault(event, []).extend(groups)
        for name, spec in plugin.servers.items():
            if name in servers:
                raise ValueError(
                    f"MCP server {name!r} is in both {plugin.name!r} and another plugin"
                )
            servers[name] = spec
    return skills, hooks, servers
