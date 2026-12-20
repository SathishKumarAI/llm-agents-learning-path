"""The widgets of one conversation: the message, the reply, a tool call panel, the approval.

Owns: how each event looks once it is on screen, and how a reply grows as text streams in.
Does not own: the layout and the colours (app.tcss), or when widgets are made (app.py).
"""

import json

from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical
from textual.screen import ModalScreen
from textual.widgets import Button, Collapsible, Markdown, Static

ARGS_SHOWN = 80  # characters of a tool call's arguments in its title


class UserMessage(Static):
    pass


class AssistantMessage(Markdown):
    """A reply that grows as text arrives. MarkdownStream renders in batches, not on each token."""

    def on_mount(self) -> None:
        self.stream = Markdown.get_stream(self)

    async def add(self, text: str) -> None:
        await self.stream.write(text)

    async def finish(self) -> None:
        await self.stream.stop()


class ToolPanel(Collapsible):
    """A tool call: the name and arguments in the title, the result inside (closed by default)."""

    def __init__(self, name: str, args: dict) -> None:
        shown = json.dumps(args, ensure_ascii=False)
        if len(shown) > ARGS_SHOWN:
            shown = shown[:ARGS_SHOWN] + "..."
        self.call = f"{name} {shown}"
        self.result = Static("running...", classes="result", markup=False)
        super().__init__(self.result, title=f"... {self.call}", collapsed=True)

    def set_result(self, content: str, error: bool) -> None:
        self.result.update(content)
        self.title = f"{'x' if error else 'ok'} {self.call}"
        self.add_class("error" if error else "done")


ARGS_ASKED = 600  # characters of a call's arguments in the approval question


class ApprovalScreen(ModalScreen[str]):
    """Ask the person about one tool call. Dismisses with "y", "n" or "a" (always)."""

    BINDINGS = [
        ("y", "answer('y')", "Yes"),
        ("n", "answer('n')", "No"),
        ("a", "answer('a')", "Always"),
    ]

    def __init__(self, name: str, args: dict) -> None:
        super().__init__()
        shown = json.dumps(args, ensure_ascii=False, indent=2)
        if len(shown) > ARGS_ASKED:
            shown = shown[:ARGS_ASKED] + "\n..."
        self.question = f"Allow {name}?\n\n{shown}"

    def compose(self) -> ComposeResult:
        with Vertical(id="approval"):
            yield Static(self.question, markup=False, id="question")
            with Horizontal(id="answers"):
                yield Button("Yes (y)", id="y", variant="success")
                yield Button("No (n)", id="n", variant="error")
                yield Button("Always (a)", id="a")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        self.dismiss(event.button.id or "n")

    def action_answer(self, answer: str) -> None:
        self.dismiss(answer)
