# `lessons/17_mcp_links/main.py`

## What this file does
It reads `mcp.json`, starts the three servers, shows how many tools each offers, keeps 5 of the 23,
and asks one question that needs all three servers.

## Why it exists
Linking servers is easy. Knowing what you linked is the part that people skip. This file makes the
agent's real tool list visible before the agent runs.

## How to think about it
Every linked server is code that you did not write, running on your machine, offering tools to a
model. Treat the tool list like a dependency list: read it, and keep only what you use.

## Block by block

### Block 1: the allow list

```python
# A linked server can bring tools you did not ask for. Keep only what this agent needs.
KEEP = {
    "shop_list_tables",
    "shop_query",
    "time_get_current_time",
    "files_list_directory",
    "files_read_text_file",
}
```

- **What:** the only 5 tools that the agent gets.
- **Why an allow list and not a deny list:** a new version of a server can add a tool. An allow list
  never lets a new tool in by itself.

### Block 2: load and open

```python
connections = load_mcp_config(CONFIG, cwd=ROOT)  # paths in the file are from the repo root
...
async with mcp_tools(connections) as tools:
```

- **What:** the file becomes connections; `mcp_tools` opens one session to each server.

### Block 3: show what was dropped

```python
dropped = sorted(t.name for t in tools if t.name not in KEEP)
policy = default_policy()
risky = [n for n in dropped if any(w in n for w in ("write", "delete", "move", "edit"))]
print(f"  dropped {len(dropped)}, for example {risky[:4]}")
print(f"  if kept, the policy would say: {policy.decide(risky[0], {})}")
```

- **What:** names the dropped tools that change files, and shows lesson 09's decision for one of
  them: `ask`.
- **Why both layers:** the allow list is the first guard. The policy is the second, for the day that
  someone adds a risky tool to `KEEP`.

## Try it

1. Print `len(kept)` before the agent runs. Check: 5.
