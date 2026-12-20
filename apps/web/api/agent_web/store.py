"""Where the web API keeps chat history: Postgres when a database URL is set, else memory.

Owns: open_checkpointer(), the one place that picks and opens the checkpointer.
Does not own: the agent (agent.py) or the thread list (threads.py).
"""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver


@asynccontextmanager
async def open_checkpointer(database_url: str) -> AsyncIterator[Any]:
    """Yield a checkpointer for the app's lifetime. Empty URL: in memory, lost on restart."""
    if not database_url:
        yield InMemorySaver()
        return
    # shortcut: one connection, so requests wait for each other. For many users, use a pool.
    async with AsyncPostgresSaver.from_conn_string(database_url) as saver:
        await saver.setup()  # creates the tables on the first start; does nothing after that
        yield saver
