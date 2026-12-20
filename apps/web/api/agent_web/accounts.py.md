# `apps/web/api/agent_web/accounts.py`

## What this file does
It stores the users (name, Argon2 hash) and the owner of each thread. With Postgres history, it
uses two tables on the checkpointer's connection. With memory history, it uses two dicts.

## Why it exists
A login needs a user to check against. "Only your own threads" needs an owner for each thread.
The checkpointer has no owner column, so this file keeps one beside it.

## How to think about it
Two small stores with the same methods (`Accounts`, a `Protocol`). `accounts_for(saver)` picks
the one that matches the history. A user and their threads are kept or lost together.

| History | Accounts | Lives until |
|---|---|---|
| `InMemorySaver` | `MemoryAccounts` | the server stops |
| `AsyncPostgresSaver` | `PostgresAccounts` | you delete them |

## Block by block

### Block 1: the tables

```python
"""CREATE TABLE IF NOT EXISTS web_threads (
    id TEXT PRIMARY KEY,
    owner TEXT NOT NULL REFERENCES web_users (id),
    created TIMESTAMPTZ NOT NULL DEFAULT now())""",
```

- **What:** `web_users` (with a `UNIQUE` name) and `web_threads`. `setup()` runs both at each
  start. `IF NOT EXISTS` makes a second run do nothing.
- **Why a foreign key:** a thread cannot have an owner that does not exist.
- **Why not in the checkpointer's tables:** those belong to LangGraph, and its migrations can
  change them.

### Block 2: a new user, with no race

```python
row = await self._one(
    "INSERT INTO web_users (id, name, password_hash) VALUES (%s, %s, %s) "
    "ON CONFLICT (name) DO NOTHING RETURNING id",
    (uuid.uuid4().hex, name, password_hash),
)
return row["id"] if row else None
```

- **What:** one statement. No row back means the name is taken, and the route gives a 409.
- **Why not "SELECT, then INSERT":** two requests for one name can both pass the SELECT. The
  unique index decides, in one step.
- **Why `%s`:** psycopg sends the values apart from the SQL text. A name like `x'; DROP ...` is
  only a string. Never build SQL with an f-string.

### Block 3: the memory store

```python
async def claim(self, thread_id: str, user_id: str) -> None:
    self.owners.setdefault(thread_id, user_id)
```

- **What:** the first owner wins. A second claim does not change it.
- **Why no lock:** no method awaits between its read and its write. In one event loop, nothing
  else can run in between.

### Block 4: pick the store

```python
if isinstance(saver, AsyncPostgresSaver):
    return PostgresAccounts(saver.conn)
return MemoryAccounts()
```

- **What:** the same connection as the history.
- **Why reuse it:** one connection, one password, one place to back up. psycopg's async
  connection lets one statement run at a time, so the two users of it wait for each other.
- **Shortcut:** one connection for everything. For many users, use a connection pool.

## What can go wrong

| Symptom | Cause | Fix |
|---|---|---|
| Users are gone after a restart | No `DATABASE_URL`: memory accounts | Set `DATABASE_URL` to a Postgres |
| `404` for an old thread after a restart | Memory owners are lost; the thread had no owner | Use Postgres, or start a new chat |
| `ForeignKeyViolation` on `web_threads` | A claim for a user ID that is not in `web_users` | Claim only with the ID from a real token |

## Try it
1. Start Postgres (see `test_postgres.py.md`), run the API, register a user. Run
   `docker exec <container> psql -U agent -d agent -c "select name, left(password_hash, 30) from web_users"`.
   Check: the hash starts with `$argon2id$v=19$m=65536,t=3,p=4`, and the password is not there.
