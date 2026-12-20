"""The users and the owner of each thread: Postgres when the history is in Postgres, else memory.

Owns: MemoryAccounts, PostgresAccounts and accounts_for(), the one place that stores a user or
an owner.
Does not own: password hashes or tokens (auth.py), or the chat history (store.py).
"""

import uuid
from dataclasses import dataclass
from typing import Any, Protocol

from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver


@dataclass(frozen=True)
class Account:
    id: str
    name: str
    password_hash: str


class Accounts(Protocol):
    async def setup(self) -> None: ...
    async def add_user(self, name: str, password_hash: str) -> str | None: ...
    async def user(self, name: str) -> Account | None: ...
    async def claim(self, thread_id: str, user_id: str) -> None: ...
    async def owner(self, thread_id: str) -> str | None: ...
    async def threads_of(self, user_id: str) -> set[str]: ...
    async def forget(self, thread_id: str) -> None: ...


class MemoryAccounts:
    """Lost on restart, like InMemorySaver. No lock: no method awaits between a read and a write."""

    def __init__(self) -> None:
        self.users: dict[str, Account] = {}  # by name
        self.owners: dict[str, str] = {}  # thread ID -> user ID

    async def setup(self) -> None:
        return None

    async def add_user(self, name: str, password_hash: str) -> str | None:
        """The new user's ID, or None if the name is taken."""
        if name in self.users:
            return None
        self.users[name] = Account(uuid.uuid4().hex, name, password_hash)
        return self.users[name].id

    async def user(self, name: str) -> Account | None:
        return self.users.get(name)

    async def claim(self, thread_id: str, user_id: str) -> None:
        self.owners.setdefault(thread_id, user_id)

    async def owner(self, thread_id: str) -> str | None:
        return self.owners.get(thread_id)

    async def threads_of(self, user_id: str) -> set[str]:
        return {thread for thread, owner in self.owners.items() if owner == user_id}

    async def forget(self, thread_id: str) -> None:
        self.owners.pop(thread_id, None)


SCHEMA = (
    """CREATE TABLE IF NOT EXISTS web_users (
        id TEXT PRIMARY KEY,
        name TEXT NOT NULL UNIQUE,
        password_hash TEXT NOT NULL,
        created TIMESTAMPTZ NOT NULL DEFAULT now())""",
    """CREATE TABLE IF NOT EXISTS web_threads (
        id TEXT PRIMARY KEY,
        owner TEXT NOT NULL REFERENCES web_users (id),
        created TIMESTAMPTZ NOT NULL DEFAULT now())""",
)


class PostgresAccounts:
    """Two tables beside the checkpointer's, on its connection (autocommit, rows as dicts).
    Every value goes in as a %s parameter, never into the SQL text."""

    def __init__(self, conn: Any) -> None:
        self.conn = conn

    async def _one(self, sql: str, params: tuple = ()) -> dict | None:
        async with self.conn.cursor() as cur:
            await cur.execute(sql, params)
            return await cur.fetchone() if cur.description else None

    async def setup(self) -> None:
        for sql in SCHEMA:
            await self._one(sql)

    async def add_user(self, name: str, password_hash: str) -> str | None:
        row = await self._one(
            "INSERT INTO web_users (id, name, password_hash) VALUES (%s, %s, %s) "
            "ON CONFLICT (name) DO NOTHING RETURNING id",
            (uuid.uuid4().hex, name, password_hash),
        )
        return row["id"] if row else None

    async def user(self, name: str) -> Account | None:
        row = await self._one(
            "SELECT id, name, password_hash FROM web_users WHERE name = %s", (name,)
        )
        return Account(**row) if row else None

    async def claim(self, thread_id: str, user_id: str) -> None:
        await self._one(
            "INSERT INTO web_threads (id, owner) VALUES (%s, %s) ON CONFLICT (id) DO NOTHING",
            (thread_id, user_id),
        )

    async def owner(self, thread_id: str) -> str | None:
        row = await self._one("SELECT owner FROM web_threads WHERE id = %s", (thread_id,))
        return row["owner"] if row else None

    async def threads_of(self, user_id: str) -> set[str]:
        async with self.conn.cursor() as cur:
            await cur.execute("SELECT id FROM web_threads WHERE owner = %s", (user_id,))
            return {row["id"] for row in await cur.fetchall()}

    async def forget(self, thread_id: str) -> None:
        await self._one("DELETE FROM web_threads WHERE id = %s", (thread_id,))


def accounts_for(saver: Any) -> Accounts:
    """The same place as the history: a user and their threads are lost or kept together."""
    if isinstance(saver, AsyncPostgresSaver):
        return PostgresAccounts(saver.conn)
    return MemoryAccounts()
