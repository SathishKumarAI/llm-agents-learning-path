# `src/agentkit/plugins.py`

## What this file does
`load_plugin(folder)` reads a plugin (manifest, skills, hooks, `.mcp.json`). `Plugin.review()` lists
every command it would run. `PluginRegistry` installs, enables and disables plugins. `merge()` joins
the parts of all enabled plugins.

## Why it exists
The CLI's `/plugin install` and `/plugin enable` (step 33) and the website both need one way to read
and manage plugins.

## How to think about it
A plugin adds nothing new. It is a folder of parts that already have loaders: `discover_skills`,
`load_hooks`, `load_mcp_config`. This module only finds the parts, checks the manifest, and keeps a
list of what is enabled.

## Block by block

### Block 1: load

```python
# ${CLAUDE_PLUGIN_ROOT} in hooks and .mcp.json is this folder, as in Claude Code.
env = {**(os.environ if env is None else env), "CLAUDE_PLUGIN_ROOT": str(folder.resolve())}
```

- **What:** every `${CLAUDE_PLUGIN_ROOT}` becomes the plugin's absolute folder.
- **Why absolute:** hooks run in the project folder and servers run in the plugin folder. An absolute
  path works from both.

### Block 2: review

```python
def review(self) -> str:
    """Every command this plugin would run. Show it to the person before they enable it."""
```

- **What:** each hook command, each server command or URL, and each skill.
- **Why:** enabling a plugin runs its commands on your machine. A person must see them first.

### Block 3: the registry

```python
def install(self, source: Path, env: Mapping[str, str] | None = None) -> str:
    """Copy a plugin folder in. It stays disabled until enable(): review it first."""
    plugin = load_plugin(source, env=env)  # refuse a bad plugin before copying anything
```

- **Why load before copy:** a broken plugin is refused at once, and nothing is left half copied.
- **Why `plugins.json` holds only names:** the state is "which are enabled". The plugin's content
  stays in its folder, so a person can read it.

### Block 4: merge

```python
for name, spec in plugin.servers.items():
    if name in servers:
        raise ValueError(f"MCP server {name!r} is in both {plugin.name!r} and another plugin")
```

- **Why refuse a clash:** two servers with one name would give two tools with one name (`x_search`).
  One would hide the other. A clear error is better than a silent swap.

## Try it

1. Install the sample plugin twice. Check: `FileExistsError`.
