"""Memory: save each conversation (thread) to SQLite, list threads, and summarize old turns.

Owns: the checkpointer factory, the thread list, and the compaction middleware with its defaults.
Does not own: the website's Postgres checkpointer (step 34) or long-term facts across threads.
"""

import sqlite3
from pathlib import Path
from typing import Any

from langchain.agents.middleware import SummarizationMiddleware
from langchain_core.language_models import BaseChatModel
from langgraph.checkpoint.sqlite import SqliteSaver

from agentkit import config


def open_checkpointer(path: Path = config.MEMORY_PATH) -> SqliteSaver:
    """A checkpointer that saves every step of every thread to one SQLite file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    # check_same_thread=False: LangGraph can run graph steps on other threads of this process.
    saver = SqliteSaver(sqlite3.connect(path, check_same_thread=False))
    saver.setup()  # create the tables now, so the file exists before the first chat
    return saver


def thread_ids(saver: SqliteSaver) -> list[str]:
    """Each saved thread once, newest first."""
    seen: dict[str, None] = {}
    for checkpoint in saver.list(None):  # newest checkpoint first
        seen.setdefault(checkpoint.config.get("configurable", {})["thread_id"], None)
    return list(seen)


def compaction(
    model: BaseChatModel,
    trigger: tuple[str, int] = ("tokens", config.SUMMARY_TRIGGER_TOKENS),
    keep: int = config.SUMMARY_KEEP_MESSAGES,
) -> Any:
    """Middleware: when the history passes `trigger`, replace old turns with one summary."""
    return SummarizationMiddleware(model, trigger=trigger, keep=("messages", keep))  # type: ignore[arg-type]
