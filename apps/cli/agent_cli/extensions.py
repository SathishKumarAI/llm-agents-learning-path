"""Extensions of the CLI: skills, plugins, MCP servers and a browser, for one project folder.

Owns: Extensions (what is loaded now), load(), open_servers() and the browser switch.
Does not own: the formats (agentkit.skills, plugins, mcp, hooks) or the commands that call these.
"""

import asyncio
import os
import sys
from contextlib import AsyncExitStack
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from langchain_core.tools import BaseTool

from agentkit import config
from agentkit.mcp import load_mcp_config, mcp_tools
from agentkit.plugins import PluginRegistry, merge
from agentkit.skills import Skill, discover_skills, make_skill_tools, skills_prompt
from agentkit.tools.browser import Browser, make_browser_tools

# Plugin commands use ${PYTHON}: this Python has the mcp package (as in lesson 20).
PLUGIN_ENV = {**os.environ, "PYTHON": sys.executable}


@dataclass
class Extensions:
    skills: list[Skill] = field(default_factory=list)
    hooks: dict[str, Any] = field(default_factory=dict)
    servers: dict[str, dict[str, Any]] = field(default_factory=dict)  # MCP connections
    mcp: list[BaseTool] = field(default_factory=list)  # tools of the servers that started
    failed: dict[str, str] = field(default_factory=dict)  # server -> why it did not start
    browser: Browser | None = None
    stop: asyncio.Event | None = None  # set it, and the holder task closes the sessions
    holder: asyncio.Task | None = None  # the one task that opens and closes them

    def tools(self) -> list[BaseTool]:
        skill_tools = make_skill_tools(self.skills) if self.skills else []
        browser_tools = make_browser_tools(self.browser) if self.browser else []
        return [*skill_tools, *self.mcp, *browser_tools]

    def prompt(self) -> str:
        return f"\n\n{skills_prompt(self.skills)}" if self.skills else ""


def registry(root: Path) -> PluginRegistry:
    return PluginRegistry(root / config.CLI_HOME)


def load(root: Path) -> Extensions:
    """Skills of the project and of enabled plugins, hooks, and MCP servers (not started yet)."""
    plugin_skills, hooks, servers = merge(registry(root).enabled(env=PLUGIN_ENV))
    folder = root / config.CLI_HOME / "skills"
    skills = [*(discover_skills(folder) if folder.is_dir() else []), *plugin_skills]
    mcp_file = root / config.MCP_CONFIG_FILE
    if mcp_file.is_file():
        for name, spec in load_mcp_config(mcp_file, env=PLUGIN_ENV, cwd=root).items():
            if name in servers:
                raise ValueError(f"MCP server {name!r} is in {mcp_file.name} and in a plugin")
            servers[name] = spec
    return Extensions(skills=skills, hooks=hooks, servers=servers)


async def _hold(ext: Extensions, ready: asyncio.Event, stop: asyncio.Event) -> None:
    """Open the sessions, wait for stop, close them: all in this one task. MCP sessions use anyio
    cancel scopes, which must close in the task that opened them. Found: a /plugin worker opened
    them and on_unmount closed them, and anyio raised "Attempted to exit cancel scope in a
    different task than it was entered in"."""
    try:
        async with AsyncExitStack() as stack:
            for name, spec in ext.servers.items():
                try:  # one broken server must not stop the others
                    ext.mcp += await stack.enter_async_context(mcp_tools({name: spec}))
                except Exception as error:  # a missing command, a crash at start, a bad URL
                    ext.failed[name] = (
                        str(error).splitlines()[0] if str(error) else type(error).__name__
                    )
            ready.set()
            await stop.wait()
    finally:
        ready.set()  # whatever happened, open_servers() must not wait for ever


async def open_servers(ext: Extensions) -> None:
    ready, ext.stop = asyncio.Event(), asyncio.Event()
    ext.holder = asyncio.create_task(_hold(ext, ready, ext.stop))
    await ready.wait()


async def close(ext: Extensions) -> None:
    if ext.stop is not None and ext.holder is not None:
        ext.stop.set()
        await ext.holder
    if ext.browser is not None:
        ext.browser.close()
