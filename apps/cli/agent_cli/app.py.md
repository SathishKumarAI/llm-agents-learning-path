# `apps/cli/agent_cli/app.py`

## What this file does
The Textual app: a scrolling log, a status line, an input line. On Enter, a worker runs one turn and
turns each event into a widget. `main()` is the `agent` command.

## Why it exists
It is the product: the place where lessons 06 to 28 become a tool that a person uses every day.

## Block by block

### Block 1: one turn in a worker

```python
@work(exclusive=True)
async def run_turn(self, text: str) -> None:
    ...
    prompt.disabled = True
```

- **Why a worker:** the app must keep drawing while the model thinks. `exclusive=True` stops a second
  turn from starting while one runs.
- **Why disable the input:** a question typed during a turn would mix two turns in one thread.

### Block 2: replies in time order

```python
if isinstance(event, Text):
    if reply is None:  # a new reply after each tool call, in time order
```

- **What:** text, then a tool panel, then more text. The screen shows them in the order they came.

### Block 3: errors keep the app open

```python
except Exception as error:  # a model or network error must not close the app
    await log.mount(Static(f"Error: {error}", classes="error", markup=False))
finally:
    ...
    prompt.disabled = False
```

- **Why:** "Ollama is not running" is a message, not a crash. The person starts Ollama and asks again.

### Block 4: read-only tools for now

```python
READ_ONLY = {"read_file", "list_files", "search"}  # write and shell tools need lesson 30's prompt
```

- **Why:** a tool that writes or runs commands in the person's project needs a permission prompt
  first. That is lesson 30.

## Try it
1. Run `uv run agent ollama:qwen38-27b` in this repo. Ask "What does src/agentkit/evals.py own?".
