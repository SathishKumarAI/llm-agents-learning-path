"""The widgets of one conversation: the person's message, the agent's reply, a tool call panel.

Owns: how each event looks once it is on screen, and how a reply grows as text streams in.
Does not own: the layout and the colours (app.tcss), or when widgets are made (app.py).
"""

import json

from textual.widgets import Collapsible, Markdown, Static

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
