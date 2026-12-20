# `lessons/23_browser_mcp/test_main.py`

## What this file does
It checks `mcp.json`: both servers are headless with a throwaway profile, DevTools MCP sends nothing
to Google, Playwright MCP is limited to the practice site, and the versions are pinned. It also
checks the score.

## Why it exists
The safe flags are easy to delete by mistake when someone edits the file. Each flag has a test, so
deleting one fails CI. The servers themselves are not started in CI (they need Node, Chrome, and
downloads).

## Block by block

### Block 1: safe defaults

```python
def test_both_browser_servers_run_headless_with_a_throwaway_profile():
    # Both servers default to a visible browser with a profile saved on disk.
    for name in ("playwright", "devtools"):
        assert "--headless" in args(name) and "--isolated" in args(name), name
```

### Block 2: privacy

```python
def test_the_devtools_server_sends_no_usage_data_to_google():
    assert {"--no-usage-statistics", "--no-performance-crux"} <= set(args("devtools"))
```

## Try it

1. Remove `--isolated` from one server. Check: the first test fails and names the server.
