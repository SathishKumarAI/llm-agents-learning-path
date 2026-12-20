"""The terminal agent: a Textual app with a scrolling conversation and an input line.

Owns: the layout, the turn worker (events to widgets, approvals), and main() (the `agent` command).
Does not own: the stream format (events.py), the widgets' looks (widgets.py, app.tcss).
"""

import argparse
import sys
import uuid
from pathlib import Path
from typing import Any

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command
from textual import work
from textual.app import App, ComposeResult
from textual.containers import VerticalScroll
from textual.widgets import Footer, Input, Static

from agent_cli.events import Approval, Done, Text, ToolCall, ToolResult, turn_events
from agent_cli.settings import load_policy, save_always
from agent_cli.widgets import ApprovalScreen, AssistantMessage, ToolPanel, UserMessage
from agentkit import config
from agentkit.agent import build_agent
from agentkit.models import get_model
from agentkit.permissions import Policy, permission_middleware
from agentkit.tools.files import make_file_tools
from agentkit.tools.shell import make_shell_tool

SYSTEM = (
    "You are a coding assistant in the person's terminal, in the project folder. Read files "
    "before you answer questions about them. Look before you change a file. If the person says "
    "no to a call, do not try it another way: ask what they want. Answer in Markdown, briefly."
)


class AgentApp(App):
    CSS_PATH = "app.tcss"
    TITLE = "agent"

    def __init__(
        self, agent: Any, model_name: str, policy: Policy | None = None, root: Path | None = None
    ) -> None:
        """policy and root: where "always" answers go. None (tests): not saved to a file."""
        super().__init__()
        self.agent, self.model_name = agent, model_name
        self.policy, self.root = policy, root
        self.thread_id = uuid.uuid4().hex  # one conversation for each start of the app
        self.tokens = 0

    def compose(self) -> ComposeResult:
        yield VerticalScroll(id="log")
        yield Static(f"{self.model_name}", id="status")
        yield Input(placeholder="Ask about this project. Ctrl+Q to quit.", id="prompt")
        yield Footer()

    def on_input_submitted(self, event: Input.Submitted) -> None:
        text = event.value.strip()
        if not text:
            return
        event.input.clear()
        self.query_one("#log").mount(UserMessage(f"> {text}", markup=False))
        self.run_turn(text)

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
            if reply is not None:
                await reply.finish()
                reply = None
            panels[event.id] = ToolPanel(event.name, event.args)
            await log.mount(panels[event.id])
        elif isinstance(event, ToolResult) and event.id in panels:
            panels[event.id].set_result(event.content, event.error)
        elif isinstance(event, Done):
            self.tokens += event.input_tokens + event.output_tokens
            status = f"{self.model_name}  |  {self.tokens:,} tokens this session"
            self.query_one("#status", Static).update(status)
        log.scroll_end(animate=False)
        return reply


def make_agent(model_name: str, root: Path, policy: Policy) -> Any:
    """All file tools and the shell. The policy allows reads, asks for writes and commands,
    and denies the commands in permissions.DENY_PATTERNS."""
    tools = [*make_file_tools(root), make_shell_tool(root)]
    return build_agent(
        get_model(model_name, temperature=0),
        tools,
        system_prompt=SYSTEM,
        middleware=permission_middleware(policy, tools),
        checkpointer=InMemorySaver(),  # a paused run waits here for the person's answer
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
    AgentApp(make_agent(args.model, root, policy), args.model, policy, root).run()


if __name__ == "__main__":
    main()
