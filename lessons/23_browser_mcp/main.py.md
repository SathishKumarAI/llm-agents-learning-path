# `lessons/23_browser_mcp/main.py`

## What this file does
It runs one browser task four ways (our tools, Playwright MCP, Playwright MCP with 4 tools, Chrome
DevTools MCP) and prints the tools, time, input tokens and score of each.

## Why it exists
Choosing between "write our own tools" and "use an MCP server" needs numbers, not opinions.

## Block by block

### Block 1: one run, measured

```python
async def run(name: str, model: Any, tools: list, site: str) -> None:
    agent = build_agent(model, tools, system_prompt=SYSTEM)
    start = time.perf_counter()
    messages = (await agent.ainvoke({"messages": [("user", TASK.format(site=site))]}))["messages"]
```

- **Why the same `SYSTEM` for all:** "act by uid or ref": our tools and Playwright MCP use `ref`,
  DevTools MCP uses `uid`. One prompt for all, so the comparison is fair.

### Block 2: the tool allow list

```python
# Each tool's schema is sent with every model call, so fewer tools cost fewer tokens.
PLAYWRIGHT_KEEP = {
    "playwright_browser_navigate",
    "playwright_browser_snapshot",
    "playwright_browser_click",
    "playwright_browser_type",
}
```

- **Measured:** the same task with these 4 tools used 15,052 input tokens, against 41,800 with all
  25. Same answer.

### Block 3: the site origin

```python
servers = load_mcp_config(CONFIG, env={**os.environ, "SITE_ORIGIN": site})
```

- **What:** the practice site's port is new each run, so `mcp.json` has `${SITE_ORIGIN}`, filled
  here (lesson 17's variables).

## Try it

1. Print `len(tools)` for each server. Check: 25 and 38.
