# `apps/web/api/tests/test_postgres.py`

## What this file does
One integration test against a real Postgres. A first app saves a turn. A second app, with a new
connection, reads the thread back, lists it, and deletes it.

## Why it exists
`InMemorySaver` and `AsyncPostgresSaver` have the same interface, but only a real database shows
that the history survives a restart. CI has no Postgres, so the test runs only when
`DATABASE_URL` is set.

## How to think about it
Two apps, not one: the second app proves the data is in the database, not in a Python object.

## Block by block

```python
pytestmark = pytest.mark.skipif(not config.DATABASE_URL, reason="set DATABASE_URL to a Postgres")
```

- **What:** skipped with no URL. `uv run pytest` shows it as `s`.

```python
SELECTOR = {"loop_factory": asyncio.SelectorEventLoop}
```

- **What:** `TestClient` runs the app on an anyio event loop. On Windows, that is the
  `ProactorEventLoop`, which psycopg refuses. `backend_options` gives it the selector loop.

The factory gets `(saver, web, name)` since lesson 36. `web` holds the shared file store and
browser; this test passes it on to `make_agent` and does not use it.

## Try it
1. Start the container from the lesson README. Run
   `DATABASE_URL=postgresql://agent:lesson34@127.0.0.1:55434/agent uv run pytest apps/web -v`.
   Check: `test_postgres.py` passes and is not skipped.
