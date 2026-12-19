# `tests/test_sql.py`

## What this file does
It tests the shop data, the Markdown output, the row limit, 7 kinds of write and attach, two
statements, a missing file, and the two tools.

## Why it exists
The SQL tool is a security boundary between a model and your data. Its tests are the attacks.

## Block by block

### Block 1: the attacks

```python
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
```

- **What:** each statement must raise `PermissionError`, and no file may appear.
- **Why `monkeypatch.chdir`:** the first version of this test checked `tmp_path` for the file, but
  the relative path `other.sqlite` resolves against the **current** folder. With the authorizer
  switched off, the armed run made `other.sqlite` in the repo folder, and the check did not see it.
  Now the current folder is the temp folder, so the check looks where the file would be.
- **Armed run:** with the authorizer line removed, 8 tests fail (measured).

### Block 2: the data is still there

```python
for sql in ("DELETE FROM orders", "DROP TABLE orders"):
    with pytest.raises(PermissionError):
        run_query(db, sql)
assert run_query(db, "SELECT COUNT(*) AS n FROM orders").endswith("| 15 |")
```

- **What:** after the refused writes, the 15 orders are still there.
- **Why:** an error message is a claim. A count is a fact.

## Try it

1. Add `"WITH x AS (SELECT 1) DELETE FROM orders"` to the attack list. Check: it is refused.
