"""The terminal agent: a Textual app with a scrolling conversation and an input line.

Owns: the layout, the turn worker that maps events to widgets, and main() (the `agent` command).
Does not own: the stream format (events.py), the widgets' looks (widgets.py, app.tcss).
"""

import argparse
import sys
import uuid
from pathlib import Path
from typing import Any

from langgraph.checkpoint.memory import InMemorySaver
from textual import work
from textual.app import App, ComposeResult
from textual.containers import VerticalScroll
from textual.widgets import Footer, Input, Static

from agent_cli.events import Done, Text, ToolCall, ToolResult, turn_events
from agent_cli.widgets import AssistantMessage, ToolPanel, UserMessage
from agentkit import config
from agentkit.agent import build_agent
from agentkit.models import get_model
from agentkit.tools.files import make_file_tools

SYSTEM = (
    "You are a coding assistant in the person's terminal, in the project folder. Read files "
    "before you answer questions about them. Answer in Markdown, briefly."
)
READ_ONLY = {"read_file", "list_files", "search"}  # write and shell tools need lesson 30's prompt


class AgentApp(App):
    CSS_PATH = "app.tcss"
    TITLE = "agent"

    def __init__(self, agent: Any, model_name: str) -> None:
        super().__init__()
        self.agent, self.model_name = agent, model_name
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
        try:
            async for event in turn_events(self.agent, text, self.thread_id):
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
        except Exception as error:  # a model or network error must not close the app
            await log.mount(Static(f"Error: {error}", classes="error", markup=False))
        finally:
            if reply is not None:
                await reply.finish()
            prompt.disabled = False
            prompt.focus()


def make_agent(model_name: str, root: Path) -> Any:
    tools = [t for t in make_file_tools(root) if t.name in READ_ONLY]
    model = get_model(model_name, temperature=0)
    return build_agent(model, tools, system_prompt=SYSTEM, checkpointer=InMemorySaver())


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="agent", description="A coding agent in your terminal.")
    parser.add_argument("model", nargs="?", default=config.LLM_MODEL)
    args = parser.parse_args(sys.argv[1:] if argv is None else argv)
    AgentApp(make_agent(args.model, Path.cwd()), args.model).run()


if __name__ == "__main__":
    main()
