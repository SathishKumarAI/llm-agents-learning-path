"""A read-only SQL tool for SQLite. The model can read each table; it cannot change or attach.

Owns: the read-only connection (with an authorizer), run_query(), and the two SQL tools.
Does not own: the sample data (agentkit.sample_data).
"""

import sqlite3
from contextlib import closing
from pathlib import Path

from langchain_core.tools import BaseTool, tool

from agentkit import config

# The authorizer allows only these actions. Everything else (write, ATTACH, PRAGMA) is denied.
_READ_ACTIONS = {
    sqlite3.SQLITE_SELECT,
    sqlite3.SQLITE_READ,
    sqlite3.SQLITE_FUNCTION,
    sqlite3.SQLITE_RECURSIVE,
}


def _authorizer(action: int, *_: object) -> int:
    return sqlite3.SQLITE_OK if action in _READ_ACTIONS else sqlite3.SQLITE_DENY


def connect_read_only(path: Path) -> sqlite3.Connection:
    """Open the file in read-only mode, and refuse every action that is not a read."""
    if not path.is_file():
        raise FileNotFoundError(f"no database {path.name}")
    # mode=ro alone is not enough: measured, ATTACH still works and creates a new file.
    conn = sqlite3.connect(f"{path.resolve().as_uri()}?mode=ro", uri=True)
    conn.set_authorizer(_authorizer)
    return conn


def run_query(path: Path, sql: str, max_rows: int = config.MAX_SQL_ROWS) -> str:
    """Run one read-only statement. Return a Markdown table, cut to max_rows rows."""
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
    if not rows:
        return "no rows"
    lines = ["| " + " | ".join(columns) + " |", "|" + "---|" * len(columns)]
    lines += ["| " + " | ".join(str(v) for v in row) + " |" for row in rows]
    return "\n".join(lines) + (f"\n... {rest} more rows" if rest else "")


def make_sql_tools(path: Path) -> list[BaseTool]:
    """Build list_tables and query for one SQLite file."""

    @tool
    def list_tables() -> str:
        """Show the CREATE TABLE statement of each table, so you know the columns."""
        sql = "SELECT sql FROM sqlite_master WHERE type = 'table' ORDER BY name"
        with closing(connect_read_only(path)) as conn:
            return "\n".join(row[0] for row in conn.execute(sql))

    @tool
    def query(sql: str) -> str:
        """Run one read-only SQL SELECT on the shop database. Returns a Markdown table."""
        return run_query(path, sql)

    return [list_tables, query]
