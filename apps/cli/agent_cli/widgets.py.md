# `apps/cli/agent_cli/widgets.py`

## What this file does
Three widgets: `UserMessage` (the question), `AssistantMessage` (a Markdown reply that grows),
`ToolPanel` (a closed panel with the call in its title and the result inside).

## Why it exists
What each event looks like is one concern. The colours are in `app.tcss`; when a widget is made is
in `app.py`.

## Block by block

```python
def on_mount(self) -> None:
    self.stream = Markdown.get_stream(self)
```

- **Why a stream:** a Markdown widget that renders again on each token is slow on long replies.
  Textual's `MarkdownStream` collects tokens and renders them in batches.

```python
super().__init__(self.result, title=f"... {self.call}", collapsed=True)
...
self.title = f"{'x' if error else 'ok'} {self.call}"
```

- **Why closed:** a file read can be 2,000 lines. The person sees that it ran, and can open it.
- **Why `markup=False` on the result:** tool output can hold `[`, which Textual reads as markup.

```python
class ApprovalScreen(ModalScreen[str]):
    """Ask the person about one tool call. Dismisses with "y", "n" or "a" (always)."""
```

- **What (lesson 30):** a modal with the call's name and its arguments (cut at 600 characters), and
  three buttons with keys `y`, `n`, `a`.
- **Why the arguments in full JSON:** the person must see the exact command or file content before
  they say yes.

```python
class TodoList(Static):
    """The agent's plan from its last write_todos call. Hidden while there is no plan."""

    def __init__(self, **kwargs: Any) -> None:
        # markup=False: Textual reads "[x]" as a markup tag and drops it (a test found this).
        super().__init__(markup=False, **kwargs)
```

- **What (lesson 32):** each todo as `[ ]` pending, `[~]` in progress, `[x]` completed, above the
  status line.
- **Found:** the first version showed " Read app.py" with no mark. Textual's markup ate `[x]`.

## Try it
1. Set `collapsed=False`. Run a turn that reads a file. Compare.
