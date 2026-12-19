# `src/agentkit/tools/sql.py`

## What this file does
It opens a SQLite file so that only reads can run, runs one statement and returns a Markdown table,
and gives two tools: `list_tables` and `query`.

## Why it exists
A model that writes SQL can write `DELETE`. In lesson 11, `llama3.1:8b` did. The tool, not the
prompt, must make that impossible.

## How to think about it
Use the database's own guard, not a text check. A text check ("does the SQL start with SELECT?")
misses `WITH x AS (...) DELETE ...`, comments, and things nobody thought of. SQLite's authorizer
sees each **action** the statement wants to do, after parsing. Allow the few read actions; deny the
rest.

## Block by block

### Block 1: the allow list

```python
# The authorizer allows only these actions. Everything else (write, ATTACH, PRAGMA) is denied.
_READ_ACTIONS = {
    sqlite3.SQLITE_SELECT,
    sqlite3.SQLITE_READ,
    sqlite3.SQLITE_FUNCTION,
    sqlite3.SQLITE_RECURSIVE,
}


def _authorizer(action: int, *_: object) -> int:
    return sqlite3.SQLITE_OK if action in _READ_ACTIONS else sqlite3.SQLITE_DENY
```

- **What:** SQLite calls `_authorizer` for each action while it prepares a statement. `SELECT`,
  reading a column, calling a function (like `SUM`) and recursive `WITH` are allowed.
- **Why an allow list:** a new kind of write in a future SQLite version is denied by default.

### Block 2: two locks

```python
def connect_read_only(path: Path) -> sqlite3.Connection:
    """Open the file in read-only mode, and refuse every action that is not a read."""
    if not path.is_file():
        raise FileNotFoundError(f"no database {path.name}")
    # mode=ro alone is not enough: measured, ATTACH still works and creates a new file.
    conn = sqlite3.connect(f"{path.resolve().as_uri()}?mode=ro", uri=True)
    conn.set_authorizer(_authorizer)
    return conn
```

- **Why `is_file()` first:** `sqlite3.connect` on a missing path makes a new empty database. The
  agent would then see "no tables" and guess. A clear error is better.
- **Why `as_uri()`:** it turns `C:\Users\...\shop.sqlite` into `file:///C:/Users/.../shop.sqlite`,
  with spaces encoded. SQLite needs a URI to read `?mode=ro`.
- **Why both locks:** `mode=ro` stops writes to this file. The authorizer also stops `ATTACH`, which
  in a test on 2026-12-19 **created** `y.sqlite` in the current folder even with `mode=ro`.

### Block 3: run and shape

```python
with closing(connect_read_only(path)) as conn:
    try:
        cursor = conn.execute(sql)
    except sqlite3.ProgrammingError as error:  # "You can only execute one statement at a time."
        raise PermissionError("send one statement at a time") from error
    except sqlite3.DatabaseError as error:
        if "not authorized" in str(error):
            raise PermissionError("the database is read-only: use SELECT only") from error
        raise
    columns = [d[0] for d in cursor.description or []]
    rows = cursor.fetchmany(max_rows)
    rest = sum(1 for _ in cursor)  # count the rows left out, without loading them
```

- **Why `closing(...)`:** `with sqlite3.connect()` does not close. `closing` does, also on errors.
- **Why `ProgrammingError` is caught first:** it is a subclass of `DatabaseError`. If the order were
  reversed, the general handler would catch it and the message would be wrong.
- **Why `PermissionError` for a denied action:** `ToolErrorMiddleware` sends the message to the
  model. "The database is read-only: use SELECT only" tells it what to do next.
- **Why `fetchmany` and `sum(1 for _ in cursor)`:** the model gets at most 50 rows, and a count of
  the rest. Counting walks the rows one at a time, so a huge table does not fill memory.

### Block 4: the tools

```python
@tool
def list_tables() -> str:
    """Show the CREATE TABLE statement of each table, so you know the columns."""
    sql = "SELECT sql FROM sqlite_master WHERE type = 'table' ORDER BY name"
    with closing(connect_read_only(path)) as conn:
        return "\n".join(row[0] for row in conn.execute(sql))
```

- **Why the CREATE statements:** they show the table names, the columns, the types and the foreign
  keys, in a form that every model has read many times.
- **Why `list_tables` is a separate tool:** the system prompt says "call `list_tables` first". The
  small model did not, and it guessed a table `sales`. The large model did, and wrote a right join.

## Try it

1. Run `run_query(db, "WITH x AS (SELECT 1) DELETE FROM orders")`. Check: `PermissionError`.
