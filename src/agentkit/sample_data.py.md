# `src/agentkit/sample_data.py`

## What this file does
It holds the rows of a small made-up bike shop, and `build_shop_db(path)` writes them to a new
SQLite file.

## Why it exists
Lessons 11 (SQL), 16 (an own MCP server) and 28 (evals) need the same data with known answers.
One module gives the same rows to all of them.

## How to think about it
Good test data for agents has three properties:

1. **Made up**, so the model cannot answer from training data and must use the tool.
2. **Fixed**, so the true answers do not change between runs.
3. **Small**, so a person can check an answer by eye: 8 products, 8 customers, 15 orders, 8 tickets.

## Block by block

### Block 1: the rows in code

```python
PRODUCTS = [  # id, name, category, price
    (1, "Trail Blazer 29", "mountain bike", 1450.0),
    ...
]
```

- **What:** each table as a list of tuples, in the column order of the schema.
- **Why rows in Python and not CSV files:** a CSV file would need its own explainer and its own
  loader. One Python file holds the data, and its explainer covers it.
- **Why the `# fmt: skip` on `ORDERS`:** three short orders on a line are easier to read than one
  per line. The comment tells ruff not to change it.

### Block 2: build

```python
def build_shop_db(path: Path) -> Path:
    """Write the shop to a new SQLite file at path (an old file there is replaced)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.unlink(missing_ok=True)
    with sqlite3.connect(path) as conn:
        conn.executescript(SCHEMA)
        conn.executemany("INSERT INTO products VALUES (?, ?, ?, ?)", PRODUCTS)
        ...
    conn.close()  # the `with` block commits but does not close; Windows cannot delete an open file
    return path
```

- **Why `unlink` first:** a run always starts from the same rows, even if a test changed the file.
- **Why `?` placeholders:** the values go to SQLite as data, never as SQL text. That is the habit
  that stops SQL injection, even when the data is our own.
- **Why `conn.close()` after `with`:** in Python, `with sqlite3.connect(...)` commits or rolls back,
  but it does **not** close the connection. On Windows, an open file cannot be deleted, so the next
  `unlink` (or a temp folder cleanup) would fail.

## Try it

1. Build the database and run `SELECT category, COUNT(*) FROM products GROUP BY category` with
   `agentkit.tools.sql.run_query`. Check: 3 accessories, 2 e-bikes.
