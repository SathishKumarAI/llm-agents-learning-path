# `lessons/17_mcp_links/test_main.py`

## What this file does
It checks the lesson's config file: three `stdio` servers run from the repo root, the time zone
variable, that each kept tool belongs to a linked server, and that the shop entry really starts.

## Why it exists
A config file breaks quietly: a typo in a server name makes the allow list keep nothing. These
tests catch that without starting servers that would need a download.

## Block by block

### Block 1: the allow list matches the servers

```python
servers = set(load_mcp_config(lesson.CONFIG, cwd=lesson.ROOT))
assert {name.split("_", 1)[0] for name in lesson.KEEP} <= servers
```

- **What:** every kept tool starts with the name of a linked server (`shop_`, `time_`, `files_`).
- **Why:** if someone renames a server in `mcp.json`, its tools get a new prefix, and the allow list
  would drop them all. This test fails first.

### Block 2: one real start

```python
# Only the shop entry: uvx and npx would download servers, which a CI run should not need.
shop = {"shop": load_mcp_config(lesson.CONFIG, cwd=lesson.ROOT)["shop"]}
```

- **What:** starts only the shop server, from the real file, and checks its tools.

## Try it

1. Rename `"shop"` to `"store"` in `mcp.json`. Run this file. Check: the allow-list test fails.
   Then change it back.
