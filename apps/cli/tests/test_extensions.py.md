# `apps/cli/tests/test_extensions.py`

## What this file does
It runs the app as `main()` builds it (with the extensions and the factory), headless, with a
scripted model, and checks: `/skills` lists a project skill; a plugin is installed **disabled**,
shown for review, then enabled with its skill and its MCP server (2 tools); a broken MCP server is
reported and the app goes on; `/browser on` gives the agent browser tools, and `off` takes them
and their allow rule away.

## Why it exists
Extensions run other people's code (plugins, servers). The tests check the safe path: review
before enable, a broken part does not stop the app, a switch off really removes the tools.

## Block by block

```python
assert notes[0].startswith("Installed, NOT enabled. It would run:")
assert "hook PreToolUse" in notes[0] and "MCP server warranty" in notes[0]  # the review
assert notes[1] == "Plugins:\n- warranty-desk (disabled)"
```

- **What:** the person sees every command that the plugin would run before it can run any.

```python
assert "- warranty: 2 tools: warranty_years, warranty_file_claim" in notes[4]
```

- **What:** the plugin's MCP server really started (a real process), and its tools are named with
  the server in front.
- **Found:** this test failed first with `Attempted to exit cancel scope in a different task than it
  was entered in`. See `extensions.py.md`, Block 2.
