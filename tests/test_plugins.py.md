# `tests/test_plugins.py`

## What this file does
It builds a small plugin in a temp folder and tests: load, a missing manifest, a name mismatch,
`review()`, install (disabled), enable and disable (saved), enable of an unknown plugin, a second
install, and `merge` with a server-name clash.

## Why it exists
Plugins come from other people. Every way a plugin can be wrong needs a clear error, and the
enabled state must survive a restart.

## Block by block

### Block 1: a plugin in code

```python
def make_plugin(root: Path, name: str = "demo", version: str = "1.0.0") -> Path:
```

- **What:** a manifest, one skill, one hook and one MCP server (the test echo server).

### Block 2: saved state

```python
registry.enable("demo")
assert [p.name for p in PluginRegistry(tmp_path / "agent").enabled(env=ENV)] == ["demo"]
```

- **Why a new `PluginRegistry`:** the second registry reads only the file. That proves the state was
  saved, not only kept in memory.

## Try it

1. Make a plugin with no `skills/` folder. Check: it loads, with an empty skill list.
