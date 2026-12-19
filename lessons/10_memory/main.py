"""Lesson 10: memory. Threads saved to SQLite survive a restart; summaries keep long chats small.

Owns: the demo for lesson 10.
Does not own: the checkpointer, thread list and compaction (agentkit.memory).

Run:  uv run python lessons/10_memory/main.py [model]
"""

import sys
import tempfile
from pathlib import Path
from typing import Any

from agentkit import config
from agentkit.agent import build_agent
from agentkit.memory import compaction, open_checkpointer, thread_ids
from agentkit.models import get_model

SYSTEM = "You are a friendly assistant. Answer in one short sentence."
TURNS = [
    "My name is Ada and I live in Avalon.",
    "I work as a nurse at night.",
    "My cat is called Turing.",
    "I am learning Python on weekends.",
    "My favourite food is dosa.",
    "I want to build a small app for my shifts.",
    "What is my name, my job, and my cat's name?",
]


def ask(agent: Any, thread: str, text: str) -> tuple[str, int]:
    """One turn. Return the reply and the input tokens that the model read for it."""
    result = agent.invoke({"messages": [("user", text)]}, {"configurable": {"thread_id": thread}})
    last = result["messages"][-1]
    return str(last.content), (last.usage_metadata or {}).get("input_tokens", 0)


def long_chat(agent: Any, thread: str) -> tuple[str, list[int]]:
    tokens = []
    for text in TURNS:
        answer, used = ask(agent, thread, text)
        tokens.append(used)
    return answer, tokens


def main(argv: list[str]) -> None:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[attr-defined]
    model = get_model(argv[1] if len(argv) > 1 else config.LLM_MODEL, temperature=0)
    db = Path(tempfile.mkdtemp()) / "memory.sqlite"

    print("--- Step 1: save a thread, then 'restart' with a new checkpointer on the same file ---")
    first = build_agent(model, [], system_prompt=SYSTEM, checkpointer=open_checkpointer(db))
    print("A:", ask(first, "ada", "Remember this: my locker code is 4417.")[0])
    del first  # the first program is gone; only the file remains
    second = build_agent(model, [], system_prompt=SYSTEM, checkpointer=open_checkpointer(db))
    print("A:", ask(second, "ada", "What is my locker code?")[0])
    print("A (new thread):", ask(second, "bob", "What is my locker code?")[0])
    print("threads in the file:", thread_ids(open_checkpointer(db)))

    print("--- Step 2: a long chat, no compaction: input tokens on each turn ---")
    plain = build_agent(model, [], system_prompt=SYSTEM, checkpointer=open_checkpointer(db))
    answer, tokens = long_chat(plain, "long-plain")
    print("tokens:", tokens, "| last answer:", answer)

    print("--- Step 3: the same chat with compaction (summarize past 6 messages, keep 2) ---")
    small = build_agent(
        model,
        [],
        system_prompt=SYSTEM,
        middleware=[compaction(model, trigger=("messages", 6), keep=2)],
        checkpointer=open_checkpointer(db),
    )
    answer, tokens = long_chat(small, "long-compact")
    print("tokens:", tokens, "| last answer:", answer)
    state = small.get_state({"configurable": {"thread_id": "long-compact"}})
    print("saved messages:", len(state.values["messages"]))
    print("summary starts:", str(state.values["messages"][0].content)[:300])


if __name__ == "__main__":
    main(sys.argv)
