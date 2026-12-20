# `apps/web/api/agent_web/store.py`

## What this file does
`open_checkpointer(database_url)` opens the place where chats are saved. A URL gives Postgres
(`AsyncPostgresSaver`). An empty URL gives `InMemorySaver`.

## Why it exists
The agent needs a checkpointer for two jobs: the history of each thread, and a paused run that
waits for an approval. The API must run in tests with no database, and in real use with one.
This file is the one switch between the two.

## How to think about it
A checkpointer saves the graph state after each step, under a `thread_id`. The agent code does
not change between memory and Postgres. Only this file knows which one is in use.

| URL | Saver | Lives until |
|---|---|---|
| empty | `InMemorySaver` | the server stops |
| `postgresql://...` | `AsyncPostgresSaver` | you delete the thread |

## Block by block

### Block 1: the memory case

```python
if not database_url:
    yield InMemorySaver()
    return
```

- **What:** no URL, no database. Tests use this path.
- **Why a context manager for memory too:** the caller writes one `async with` for both cases.

### Block 2: Postgres

```python
async with AsyncPostgresSaver.from_conn_string(database_url) as saver:
    await saver.setup()  # creates the tables on the first start; does nothing after that
    yield saver
```

- **What:** opens one async connection, creates the tables if they are missing, and closes the
  connection when the app stops.
- **Why `setup()` on each start:** it runs the table migrations. A second run does nothing.
- **Why one connection:** it is the simplest thing that works. The saver has a lock, so requests
  wait for each other. For many users, give `AsyncPostgresSaver` an `AsyncConnectionPool`.

## What can go wrong

| Symptom | Cause | Fix |
|---|---|---|
| `psycopg.InterfaceError: Psycopg cannot use the 'ProactorEventLoop' to run in async mode.` | Windows, the default event loop | Start with `uv run agent-web`, or give uvicorn `--loop asyncio:SelectorEventLoop` |
| `connection failed` at start | No Postgres at that URL | Start Postgres, or leave `DATABASE_URL` empty |

## Try it
1. Start Postgres in Docker (see the lesson README). Run the app with `DATABASE_URL` set. Check:
   `GET /healthz` says `"history": "postgres"`.
