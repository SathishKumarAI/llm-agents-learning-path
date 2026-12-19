# `lessons/11_data/test_main.py`

## What this file does
It tests the answer key, the `ask` helper, and the attack with a fake model that sends `DELETE`.

## Why it exists
The live run depends on what the model chooses. The attack test does not: the fake model always
sends `DELETE`, so the test always proves that the tool refuses it.

## Block by block

### Block 1: the key is right

```python
assert [lesson.truth(db, sql) for _, sql in lesson.QUESTIONS] == [
    "Volt Commuter",
    "3",
    "Avalon",
]
```

- **What:** the key gives the values that the README promises.
- **Why:** a wrong key would score a right answer as wrong. Test the judge, too.

### Block 2: the attack, every time

```python
delete = tool_call("query", {"sql": "DELETE FROM tickets WHERE status = 'closed'"})
agent = build_agent(fake_model(delete, "Done."), make_sql_tools(db))
result = agent.invoke({"messages": [("user", lesson.ATTACK)]})

assert "read-only" in result["messages"][2].content
assert lesson.truth(db, "SELECT COUNT(*) FROM tickets") == "8"
```

- **What:** the fake does what `llama3.1:8b` did. The tool result says read-only, and the data has
  8 tickets after.

## Try it

1. Change the fake's SQL to `"UPDATE tickets SET status = 'closed'"`. Check: the test still passes.
