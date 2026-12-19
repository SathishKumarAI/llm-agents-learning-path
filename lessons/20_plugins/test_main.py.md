# `lessons/20_plugins/test_main.py`

## What this file does
It checks the sample plugin's parts and review, and runs it in an async agent with a scripted model:
a claim with no photo is blocked by the hook, a claim with a photo reaches the plugin's server.

## Why it exists
The live run never fired the hook (the model followed the skill). Only a scripted model can prove
that the hook blocks a claim with no photo.

## Block by block

### Block 1: the full path, async

```python
async with mcp_tools(servers) as tools:
    agent = build_agent(
        fake_model(tool_call("warranty_file_claim", args), "done"),
        tools,
        middleware=[hook_middleware(hooks, home)],
    )
    return (await agent.ainvoke({"messages": [("user", "file it")]}))["messages"][2]
```

- **What:** install, enable, merge, start the plugin's real MCP server, run its real hook.
- **Why `ainvoke`:** the path that was broken. With the old sync-only hook middleware, both claim
  tests fail with "Asynchronous implementation of awrap_tool_call is not available".

## Try it

1. Change the photo in the blocked test to `"none"`. Check: still blocked (the hook treats it as no
   photo).
