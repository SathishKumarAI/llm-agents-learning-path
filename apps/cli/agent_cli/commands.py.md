# `apps/cli/agent_cli/commands.py`

## What this file does
The slash commands: `/help`, `/clear`, `/model`, `/cost`, `/resume`, `/compact`. A line that starts
with `/` goes to `run_command`, not to the model.

## Why it exists
Some actions are about the session, not the task: start over, change the model, see the cost, open
an old conversation, make room in the context. They must be instant and exact, so code does them,
not the model.

## How to think about it
One table, `COMMANDS`: name -> (one-line help, handler). `/help` prints the table, so a new command
is in the help as soon as it is in the table.

| Command | What it changes |
|---|---|
| `/clear` | A new thread ID. The old thread stays in SQLite |
| `/model x` | A new agent on the same checkpointer and thread: the conversation goes on |
| `/cost` | Nothing: it reads the token counts |
| `/resume n` | The thread ID, then draws the saved messages |
| `/compact` | The thread's messages: old turns become one summary |

## Block by block

### Block 1: never a guessed price

```python
def price(model_name: str, tokens_in: int, tokens_out: int) -> str:
    """Cost text, from config.PRICES. A model with no price says so; a price is never guessed."""
```

- **Why:** a wrong cost is worse than no cost. `config.PRICES` holds only checked prices.
- **Since lesson 39:** `agentkit.costs.cost_usd` does the math, so the CLI and the web app give
  the same number for the same tokens. The longest matching prefix wins.

### Block 2: compact keeps the last turn whole

```python
# Keep the last turn whole: a cut inside it could split a tool call from its result.
old, kept = messages[: humans[-1]], messages[humans[-1] :]
...
new = [
    RemoveMessage(id=REMOVE_ALL_MESSAGES),
    HumanMessage(f"{SUMMARY_PREFIX}\n{summary.content}"),
    AIMessage("Understood."),
    *kept,
]
```

- **Why the cut is at a person's message:** an `AIMessage` with a tool call and its `ToolMessage`
  must stay together, or the provider refuses the history.
- **`RemoveMessage(id=REMOVE_ALL_MESSAGES)`:** LangGraph's message reducer removes all old messages,
  then adds the new list.
- **Why "Understood.":** the history must go person, assistant, person. A summary as a person's
  message, then the kept turn, would put two person messages in a row.

### Block 3: `/plan` (lesson 32)

```python
app.policy.plan_mode = not app.policy.plan_mode
app.update_status()
```

- **What:** one flag on the policy. `DenyMiddleware` reads it on each tool call, so the change works
  at once, with no new agent.

### Block 4: extensions (lesson 33)

```python
# Installed, not enabled: a plugin runs commands, so the person reads them first.
app.note(f"Installed, NOT enabled. It would run:\n{review}\nEnable: /plugin enable {name}")
```

- **What:** `/plugin install` copies the folder and shows `Plugin.review()`: every hook command and
  server command. Only `/plugin enable` loads it.

```python
# confirm_action=None: a "Buy now" or "Delete" click is refused (lesson 26). The CLI has
# no way yet to ask from the browser's thread; the refusal is the safe default.
app.ext.browser = Browser()
if app.policy is not None:
    app.policy.allow_tools |= BROWSER_READS
```

- **What:** `/browser on` starts a headless Chromium (public sites only, `check_url` of lesson 21).
  Open and snapshot run with no question; clicks and typing ask; risky clicks are refused.
- **Not done:** attaching to your own Chrome (lesson 24) needs the per-site question from the
  browser's thread. That is an exercise.

## Try it
1. Add `/tokens` that prints only the token counts. Check: `/help` lists it with no other change.
