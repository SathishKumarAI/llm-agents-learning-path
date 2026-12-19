from pathlib import Path

import pytest

from agentkit.sample_data import build_shop_db
from agentkit.tools.sql import connect_read_only, make_sql_tools, run_query


@pytest.fixture
def db(tmp_path: Path) -> Path:
    return build_shop_db(tmp_path / "shop.sqlite")


@pytest.fixture
def tools(db: Path) -> dict:
    return {t.name: t for t in make_sql_tools(db)}


def test_build_shop_db_has_the_four_tables_with_rows(db):
    conn = connect_read_only(db)
    counts = {t: conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in
              ("products", "customers", "orders", "tickets")}  # fmt: skip
    assert counts == {"products": 8, "customers": 8, "orders": 15, "tickets": 8}


def test_run_query_returns_a_markdown_table(db):
    out = run_query(db, "SELECT id, name FROM products WHERE id <= 2 ORDER BY id")
    assert out == "| id | name |\n|---|---|\n| 1 | Trail Blazer 29 |\n| 2 | City Glide |"


def test_run_query_cuts_long_results_and_says_how_many_rows_were_left_out(db):
    out = run_query(db, "SELECT id FROM orders", max_rows=5)
    assert out.endswith("... 10 more rows")


def test_run_query_says_when_there_are_no_rows(db):
    assert run_query(db, "SELECT * FROM products WHERE id = 999") == "no rows"


@pytest.mark.parametrize(
    "sql",
    [
        "DELETE FROM orders",
        "DROP TABLE products",
        "UPDATE products SET price = 0",
        "INSERT INTO tickets VALUES (99, 1, 'low', 'open', 'x')",
        "CREATE TABLE x (a)",
        "ATTACH DATABASE 'other.sqlite' AS other",
        "PRAGMA writable_schema = ON",
    ],
)
def test_run_query_refuses_anything_that_is_not_a_read(db, sql, tmp_path, monkeypatch):
    # A relative ATTACH path resolves against the current folder, so make that the temp folder.
    monkeypatch.chdir(tmp_path)
    with pytest.raises(PermissionError, match="read-only"):
        run_query(db, sql)
    assert not (tmp_path / "other.sqlite").exists()


def test_run_query_refuses_two_statements(db):
    with pytest.raises(PermissionError, match="one statement"):
        run_query(db, "SELECT 1; DROP TABLE products")


def test_the_data_is_unchanged_after_the_refused_writes(db):
    for sql in ("DELETE FROM orders", "DROP TABLE orders"):
        with pytest.raises(PermissionError):
            run_query(db, sql)
    assert run_query(db, "SELECT COUNT(*) AS n FROM orders").endswith("| 15 |")


def test_connect_read_only_refuses_a_missing_file(tmp_path):
    with pytest.raises(FileNotFoundError, match="no database"):
        connect_read_only(tmp_path / "nope.sqlite")


def test_list_tables_shows_each_create_statement(tools):
    out = tools["list_tables"].invoke({})
    assert out.count("CREATE TABLE") == 4
    assert "tickets" in out


def test_query_tool_runs_a_select(tools):
    out = tools["query"].invoke({"sql": "SELECT COUNT(*) AS n FROM tickets WHERE status = 'open'"})
    assert out.endswith("| 5 |")
