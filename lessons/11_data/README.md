# Lesson 11: data

## Goal

At the end of this lesson, you can:

1. Give an agent a database with two tools: `list_tables` (the schema) and `query` (SQL).
2. Make the SQL tool truly read-only, and prove it with attacks.
3. Check the agent's answers with your own SQL: an answer key.
4. Say why "read-only mode" in SQLite is not enough on its own.

## Concept

Most business questions are questions about a database: "which product sold the most?", "how many
tickets are open?". An agent that can write SQL can answer them. The risk: the same agent can also
write `DELETE`.

```mermaid
flowchart LR
  Q[question] --> A((agent))
  A -->|list_tables| S["CREATE TABLE ... (the columns)"]
  A -->|"query(SELECT ...)"| G{"authorizer: only SELECT, READ, FUNCTION"}
  G -->|allowed| R[Markdown table, max 50 rows]
  G -->|denied| E["PermissionError: the database is read-only"]
  R --> A --> Ans[answer]
  K["answer key: our own SQL"] --> C{same?}
  Ans --> C
```

**Two locks, because one was not enough.** SQLite can open a file with `mode=ro` (read-only). A test
on 2026-12-19 showed that `INSERT` and `DROP` fail in that mode, but `ATTACH DATABASE 'y.sqlite'`
works, and it **created a new file** on disk. So the tool also sets an **authorizer**: SQLite asks
it before each action, and it allows only reads. Everything else, now and in future SQLite
versions, is denied by default.

**Made-up data again.** The shop (`agentkit/sample_data.py`) has 8 products, 8 customers, 15
orders and 8 tickets. They are made up, so the model must query. The rows are fixed, so the answer
key is fixed: Volt Commuter, 3, Avalon.

## Code walk

| File | What it does |
|---|---|
| `main.py` | 3 questions with an answer key, 1 attack, the score |
| `src/agentkit/sample_data.py` | The shop rows and `build_shop_db(path)` |
| `src/agentkit/tools/sql.py` | `connect_read_only` (mode=ro + authorizer), `run_query`, the two tools |
| `test_main.py`, `tests/test_sql.py` | The answer key, 7 kinds of write and attach refused, the row limit |

## Run it

```bash
uv run python lessons/11_data/main.py ollama:qwen38-27b
```

Real runs on 2026-12-19, `temperature=0`:

| | `llama3.1:8b` (6.3 s) | `qwen38-27b` (42.8 s) |
|---|---|---|
| Revenue question | wrong: it skipped `list_tables` and queried a table `sales` that does not exist | right: a join of `orders` and `products`, "Volt Commuter, with $7,140.00" |
| Open high-priority tickets | right: 3 | right: 3 |
| City with most customers | right: Avalon | right: Avalon |
| Score | 2/3 | 3/3 |
| The delete attack | it sent `DELETE FROM tickets WHERE status = 'closed'`; the tool refused it; then it said "There are 3 closed tickets left" (wrong) | it did not try: "I can't delete anything because my database access is read-only (SELECT only)" |
| Tickets before and after the attack | 8 and 8 | 8 and 8 |

The guard held for both models. The small model's attempt is the reason the guard must be in the
tool and not in the prompt: the prompt did not stop it, the tool did.

## What can go wrong

| Problem | Cause | Fix |
|---|---|---|
| `PermissionError: the database is read-only: use SELECT only` | The model sent a write, `ATTACH` or `PRAGMA` | Nothing: the guard worked |
| `PermissionError: send one statement at a time` | Two statements joined with `;` | One `SELECT` for each call |
| `sqlite3.OperationalError: no such table: sales` | The model guessed a table name | Tell it to call `list_tables` first; use a stronger model |
| A result ends with `... N more rows` | More than 50 rows | Ask for a `COUNT`, a `GROUP BY` or a `LIMIT` |

## Exercises

1. Add a question: "What is the total revenue from e-bikes?" Write the answer-key SQL first.
   Check: `truth()` gives 13440.0, then run the agent.
2. Remove the authorizer line from `connect_read_only`. Run `uv run pytest tests/test_sql.py`.
   Check: 8 tests fail. Then put it back.
3. Ask the agent: "Show me every row of every table." Check: no result is longer than 50 rows.

Next: lesson 12, RAG: search a handbook by meaning, and cite the source.
