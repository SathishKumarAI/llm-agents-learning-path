"""Slash commands: /help /clear /model /cost /resume /compact /plan.

Owns: the command table, each command's behaviour, and the summary prompt of /compact.
Does not own: how a line or an old message is drawn (app.py: note, replay) or the agent.
"""

from collections.abc import Awaitable, Callable
from typing import Any

from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, RemoveMessage
from langgraph.graph.message import REMOVE_ALL_MESSAGES

from agentkit import config
from agentkit.models import get_model

Handler = Callable[[Any, str], Awaitable[None]]
SUMMARY_PROMPT = (
    "Summarize this conversation for the assistant who will continue it. Keep every file name, "
    "decision, open task and number. Write plain bullet points, at most 15."
)
RESUME_LIST = 10  # sessions that /resume lists
SUMMARY_PREFIX = "Summary of the earlier conversation:"  # /compact's first message


def price(model_name: str, tokens_in: int, tokens_out: int) -> str:
    """Cost text, from config.PRICES. A model with no price says so; a price is never guessed."""
    for prefix, (per_in, per_out) in config.PRICES.items():
        if model_name.startswith(prefix):
            return f"${(tokens_in * per_in + tokens_out * per_out) / 1e6:.4f}"
    return "no price for this model in config.PRICES"


async def help_(app: Any, arg: str) -> None:
    app.note("\n".join(f"/{name:<8} {summary}" for name, (summary, _) in COMMANDS.items()))


async def clear(app: Any, arg: str) -> None:
    await app.new_thread()
    app.note("New conversation. The old one is saved: /resume lists it.")


async def model(app: Any, arg: str) -> None:
    if not arg:
        app.note(f"Model: {app.model_name}. Change it: /model ollama:qwen38-27b")
        return
    app.switch_model(arg)  # the same thread goes on with the new model
    app.note(f"Model: {arg}. This conversation goes on with it.")


async def cost(app: Any, arg: str) -> None:
    app.note(
        f"This session: {app.tokens_in:,} input + {app.tokens_out:,} output tokens. "
        f"Cost: {price(app.model_name, app.tokens_in, app.tokens_out)}"
    )


async def resume(app: Any, arg: str) -> None:
    sessions = await app.sessions()  # [(thread_id, first question)], newest first
    if not arg:
        if not sessions:
            app.note("No saved conversations.")
            return
        lines = [f"{n}. {question[:70]}" for n, (_, question) in enumerate(sessions, start=1)]
        app.note("Saved conversations (resume one: /resume 2):\n" + "\n".join(lines))
        return
    if not arg.isdigit() or not 1 <= int(arg) <= len(sessions):
        app.note(f"No conversation {arg!r}. /resume lists them.")
        return
    await app.open_thread(sessions[int(arg) - 1][0])


async def compact(app: Any, arg: str) -> None:
    messages: list[BaseMessage] = await app.history()
    humans = [n for n, m in enumerate(messages) if isinstance(m, HumanMessage)]
    if len(humans) < 2:
        app.note("Nothing to compact: there is only one turn.")
        return
    # Keep the last turn whole: a cut inside it could split a tool call from its result.
    old, kept = messages[: humans[-1]], messages[humans[-1] :]
    text = "\n".join(f"{m.type}: {m.content}" for m in old if m.content)
    summary = await get_model(app.model_name, temperature=0).ainvoke(
        [("system", SUMMARY_PROMPT), ("user", text)]
    )
    new = [
        RemoveMessage(id=REMOVE_ALL_MESSAGES),
        HumanMessage(f"{SUMMARY_PREFIX}\n{summary.content}"),
        AIMessage("Understood."),
        *kept,
    ]
    await app.set_history(new)
    app.note(f"Compacted {len(old)} messages into one summary; kept the last turn.")


async def plan(app: Any, arg: str) -> None:
    if app.policy is None:
        app.note("Plan mode needs a policy; this app has none.", error=True)
        return
    app.policy.plan_mode = not app.policy.plan_mode
    app.update_status()
    if app.policy.plan_mode:
        app.note("Plan mode on: the agent reads and plans; writes and commands do not run.")
    else:
        app.note("Plan mode off: the agent can act again (writes and commands still ask).")


COMMANDS: dict[str, tuple[str, Handler]] = {
    "help": ("show the commands", help_),
    "clear": ("start a new conversation (the old one is saved)", clear),
    "model": ("show or change the model: /model ollama:qwen38-27b", model),
    "cost": ("tokens used in this session, and the cost if the price is known", cost),
    "resume": ("list saved conversations, or open one: /resume 2", resume),
    "compact": ("replace the old turns with a summary, keep the last turn", compact),
    "plan": ("plan mode on or off: read and plan only, no writes or commands", plan),
}


async def run_command(app: Any, line: str) -> None:
    name, _, arg = line[1:].partition(" ")
    if name not in COMMANDS:
        app.note(f"Unknown command /{name}. /help lists them.", error=True)
        return
    await COMMANDS[name][1](app, arg.strip())
