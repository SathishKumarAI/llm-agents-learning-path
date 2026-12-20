"""The terminal agent: a Textual app with a scrolling conversation and an input line.

Owns: the layout, the turn worker (events to widgets, approvals), input routing, and main().
Does not own: the stream (agentkit.events), commands, sessions (sessions.py), the looks.
"""

import argparse
import sys
import uuid
from collections.abc import Callable
from pathlib import Path
from typing import Any

from langchain.agents.middleware import TodoListMiddleware
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command
from textual import work
from textual.app import App, ComposeResult
from textual.containers import VerticalScroll
from textual.widgets import Footer, Input, Static

from agent_cli.commands import run_command
from agent_cli.context import project_prompt
from agent_cli.extensions import Extensions, close, load, open_servers
from agent_cli.sessions import SessionsMixin, open_saver
from agent_cli.settings import load_policy, save_always
from agent_cli.widgets import ApprovalScreen, AssistantMessage, TodoList, ToolPanel, UserMessage
from agentkit import config
from agentkit.agent import build_agent
from agentkit.events import Approval, Done, Text, ToolCall, ToolResult, turn_events
from agentkit.hooks import hook_middleware
from agentkit.models import get_model
from agentkit.permissions import Policy, permission_middleware
from agentkit.tools.files import make_file_tools
from agentkit.tools.shell import make_shell_tool

SYSTEM = (
    "You are a coding assistant in the person's terminal, in the project folder. Read files "
    "before you answer questions about them. Look before you change a file. If the person says "
    "no to a call, do not try it another way: ask what they want. Answer in Markdown, briefly."
)


class AgentApp(SessionsMixin, App):
    CSS_PATH = "app.tcss"
    TITLE = "agent"

    def __init__(
        self,
        agent: Any,
        model_name: str,
        policy: Policy | None = None,
        root: Path | None = None,
        factory: Callable[[str, Any, Extensions], Any] | None = None,
        sessions_path: Path | None = None,
    ) -> None:
        """agent: a ready agent (tests), or None to build one with factory(model, saver, ext) at
        start. policy and root: where "always" answers go. factory: also used by /model,
        /plugin and /browser, which build a new agent on the same checkpointer."""
        super().__init__()
        self.agent, self.model_name = agent, model_name
        self.policy, self.root = policy, root
        self.factory, self.sessions_path = factory, sessions_path
        self.ext = Extensions()
        self.thread_id = uuid.uuid4().hex  # a new conversation for each start; /resume opens old
        self.tokens_in = self.tokens_out = 0

    async def on_mount(self) -> None:
        if self.agent is None and self.factory is not None:
            saver = await open_saver(self.sessions_path)
            await self.reload_extensions()
            self.agent = self.factory(self.model_name, saver, self.ext)

    async def reload_extensions(self, rebuild: bool = False) -> None:
        """Load skills, plugins and MCP servers again; keep the browser. rebuild: a new agent on
        the same checkpointer and thread, so the conversation goes on with the new tools."""
        if self.root is None:
            return
        browser, self.ext.browser = self.ext.browser, None
        await close(self.ext)
        try:
            self.ext = load(self.root)
        except ValueError as error:  # two servers with one name, a broken plugin
            self.ext = Extensions()
            self.note(f"Extensions not loaded: {error}", error=True)
        self.ext.browser = browser
        await open_servers(self.ext)
        for name, why in self.ext.failed.items():
            self.note(f"MCP server {name} did not start: {why}", error=True)
        if rebuild and self.factory is not None and self.agent is not None:
            self.agent = self.factory(self.model_name, self.agent.checkpointer, self.ext)

    async def on_unmount(self) -> None:
        await close(self.ext)
        conn = getattr(getattr(self.agent, "checkpointer", None), "conn", None)
        if conn is not None:  # the SQLite connection of AsyncSqliteSaver
            await conn.close()

    def note(self, text: str, error: bool = False) -> None:
        """A line from the app itself (a command's output), not from the model."""
        self.chat_log().mount(Static(text, classes="error" if error else "notice", markup=False))
        self.chat_log().scroll_end(animate=False)

    def switch_model(self, name: str) -> None:
        if self.factory is None:
            raise RuntimeError("this app was started with a fixed agent")
        self.agent = self.factory(name, self.agent.checkpointer, self.ext)
        self.model_name = name
        self.update_status()

    def update_status(self) -> None:
        tokens = self.tokens_in + self.tokens_out
        mode = "PLAN MODE (/plan to leave)  |  " if self.policy and self.policy.plan_mode else ""
        status = f"{mode}{self.model_name}  |  {tokens:,} tokens this session  |  /help"
        self.query_one("#status", Static).update(status)

    def compose(self) -> ComposeResult:
        yield VerticalScroll(id="log")
        yield TodoList(id="todos")
        yield Static(f"{self.model_name}  |  /help", id="status")
        yield Input(placeholder="Ask about this project. Ctrl+Q to quit.", id="prompt")
        yield Footer()

    def on_input_submitted(self, event: Input.Submitted) -> None:
        text = event.value.strip()
        if not text:
            return
        event.input.clear()
        self.query_one("#log").mount(UserMessage(f"> {text}", markup=False))
        if text.startswith("/"):
            self.run_slash(text)
        else:
            self.run_turn(text)

    @work(exclusive=True)
    async def run_slash(self, line: str) -> None:
        try:
            await run_command(self, line)
        except Exception as error:  # a failed command must not close the app
            self.note(f"Error: {error}", error=True)

    @work(exclusive=True)
    async def run_turn(self, text: str) -> None:
        log = self.query_one("#log", VerticalScroll)
        prompt = self.query_one("#prompt", Input)
        prompt.disabled = True
        panels: dict[str, ToolPanel] = {}
        reply: AssistantMessage | None = None
        seen: set[str] = set()
        request: str | Command | None = text
        try:
            while request is not None:  # a paused run resumes in the same loop
                approval: Approval | None = None
                async for event in turn_events(self.agent, request, self.thread_id, seen):
                    if isinstance(event, Approval):
                        approval = event
                        continue
                    reply = await self.show(event, log, panels, reply)
                request = None if approval is None else await self.ask(approval)
        except Exception as error:  # a model or network error must not close the app
            await log.mount(Static(f"Error: {error}", classes="error", markup=False))
        finally:
            if reply is not None:
                await reply.finish()
            prompt.disabled = False
            prompt.focus()

    async def ask(self, approval: Approval) -> Command:
        """One question for each paused call. "Always" changes the policy before the resume,
        because the resumed run goes on to later calls (the lesson 09 bug)."""
        decisions: list[dict[str, Any]] = []
        for action in approval.requests:
            answer = await self.push_screen_wait(ApprovalScreen(action["name"], action["args"]))
            if answer == "a":
                if self.policy is not None:
                    self.policy.always_allow(action["name"], action["args"])
                if self.root is not None:
                    save_always(self.root, action["name"], action["args"])
            if answer in ("y", "a"):
                decisions.append({"type": "approve"})
            else:
                decisions.append({"type": "reject", "message": "The person said no to this call."})
        return Command(resume={"decisions": decisions})

    async def show(
        self,
        event: Any,
        log: VerticalScroll,
        panels: dict[str, ToolPanel],
        reply: AssistantMessage | None,
    ) -> AssistantMessage | None:
        """Put one event on screen. Returns the reply that is open now, or None."""
        if isinstance(event, Text):
            if reply is None:  # a new reply after each tool call, in time order
                reply = AssistantMessage()
                await log.mount(reply)
            await reply.add(event.text)
        elif isinstance(event, ToolCall):
            if event.name == "write_todos":  # the plan: shown above the status line, too
                self.query_one("#todos", TodoList).show(event.args.get("todos", []))
            if reply is not None:
                await reply.finish()
                reply = None
            panels[event.id] = ToolPanel(event.name, event.args)
            await log.mount(panels[event.id])
        elif isinstance(event, ToolResult) and event.id in panels:
            panels[event.id].set_result(event.content, event.error)
        elif isinstance(event, Done):
            self.tokens_in += event.input_tokens
            self.tokens_out += event.output_tokens
            self.update_status()
        log.scroll_end(animate=False)
        return reply


def make_agent(
    model_name: str,
    root: Path,
    policy: Policy,
    checkpointer: Any = None,
    ext: Extensions | None = None,
) -> Any:
    """All file tools, the shell and a todo list. The policy allows reads, asks for writes and
    commands, and denies the commands in permissions.DENY_PATTERNS. AGENTS.md joins the prompt."""
    ext = ext or Extensions()
    tools = [*make_file_tools(root), make_shell_tool(root), *ext.tools()]
    hooks = [hook_middleware(ext.hooks, root)] if ext.hooks else []
    return build_agent(
        get_model(model_name, temperature=0),
        tools,
        system_prompt=SYSTEM + project_prompt(root) + ext.prompt(),
        # TodoListMiddleware (LangChain) adds the write_todos tool and a "todos" state key.
        # Hooks run inside the permission check: a denied call never reaches a hook.
        middleware=[TodoListMiddleware(), *permission_middleware(policy, tools), *hooks],
        # A paused run waits here for the person's answer; /resume reads old threads from it.
        checkpointer=checkpointer if checkpointer is not None else InMemorySaver(),
    )


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="agent", description="A coding agent in your terminal.")
    parser.add_argument("model", nargs="?", default=config.LLM_MODEL)
    args = parser.parse_args(sys.argv[1:] if argv is None else argv)
    root = Path.cwd()
    try:
        policy = load_policy(root)
    except ValueError as error:  # a broken settings file: say where, do not start
        sys.exit(f"agent: {error}")
    AgentApp(
        None,
        args.model,
        policy,
        root,
        factory=lambda name, saver, ext: make_agent(name, root, policy, saver, ext),
        sessions_path=root / config.MEMORY_PATH,
    ).run()


if __name__ == "__main__":
    main()
