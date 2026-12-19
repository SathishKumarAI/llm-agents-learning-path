# Lesson 20: plugins

## Goal

At the end of this lesson, you can:

1. Bundle a skill, an MCP server and a hook into one plugin folder (Claude Code's layout).
2. Install a plugin, review every command it would run, then enable it.
3. Merge the parts of all enabled plugins into one agent, and disable a plugin to remove them.
4. Say why a plugin adds tools only through MCP servers, never as Python code that the agent imports.

## Concept

Lessons 15 to 19 built the parts: MCP servers (tools), skills (know-how), hooks (rules). A plugin
puts the parts for one job into one folder, so a person can share it and install it in one step.

```text
warranty-desk/
  .claude-plugin/plugin.json      name, version, description
  skills/warranty-claim/SKILL.md  how to decide a claim
  .mcp.json                       starts servers/warranty_server.py (tools: years, file_claim)
  servers/warranty_server.py
  hooks/hooks.json                PreToolUse on warranty_file_claim
  hooks/require_photo.py          blocks a claim with no photo
```

```mermaid
flowchart LR
  S[plugin folder] -->|install: copy, still disabled| R[".agent/plugins/"]
  R -->|review: every command it would run| P{person}
  P -->|enable| E[plugins.json: enabled]
  E -->|merge| A["agent: skills + MCP tools + hooks"]
  E -->|disable| X[nothing from it]
```

**A plugin is code that runs on your machine.** Its hooks and its MCP servers are commands. So the
registry never enables a plugin at install time, and `review()` prints each command first. This is
the same trust step as installing any package: read what it does before you run it.

**Why tools only through MCP.** A plugin could ship Python that the agent imports. Then a bug or a
bad line in the plugin runs inside the agent's own process, with all its memory and keys. An MCP
server runs in its own process, with a small environment (lesson 17: no API keys unless passed).

`${CLAUDE_PLUGIN_ROOT}` in `hooks.json` and `.mcp.json` is the plugin's own folder, as in Claude
Code, so a plugin works wherever it is installed.

## Code walk

| File | What it does |
|---|---|
| `plugins/warranty-desk/` | The sample plugin (see the tree above) |
| `src/agentkit/plugins.py` | `load_plugin`, `Plugin.review`, `PluginRegistry`, `merge` |
| `main.py` | Install, review, enable, use, disable |
| `test_main.py`, `tests/test_plugins.py` | The format, the registry, and the plugin's hook and server in an async agent |

## Run it

```bash
uv run python lessons/20_plugins/main.py ollama:qwen38-27b
```

Real run on 2026-12-19, `qwen38-27b` (15.8 s; paths shortened):

```text
--- Step 1: install. The plugin is copied in, but not enabled ---
  enabled: []
--- Step 2: review every command it would run, then enable ---
  warranty-desk 1.0.0: Warranty claims for Brightwater Bikes: a claim skill, a warranty MCP server, ...
    hook PreToolUse: ".venv\Scripts\python.exe" "<home>\plugins\warranty-desk/hooks/require_photo.py"
    MCP server warranty: .venv\Scripts\python.exe <home>\plugins\warranty-desk/servers/warranty_server.py
    skill warranty-claim: Decide if a broken part is under warranty and file the claim. ...
--- Step 3: use it ---
    tool load_skill: # Warranty claim ...
    tool warranty_years: battery: 3 years or 800 full charge cycles; replaced if under 60% capacity
  A: Good news - your claim is valid ... However, a warranty claim requires a photo ...
     Please send me a photo of the battery ...
    tool warranty_file_claim: claim 1001 filed for order 7, part battery, photo battery-order7.jpg
  A: Claim filed successfully! Claim number: 1001 ...
--- Step 4: disable. Its skill, tools and hook are gone ---
  skills 0, hook events 0, MCP servers 0
```

The model followed the skill ("a claim needs a photo; ask for one"), so the photo hook did not have
to fire. The hook is the guard for the day the model does not follow the skill: `test_main.py`
makes a scripted model file a claim with no photo, and the hook blocks it.

### A bug found by this lesson

The first live run failed on every tool call with:

```text
Error: Asynchronous implementation of awrap_tool_call is not available.
```

MCP tools are async, so the agent ran with `ainvoke`. The hook middleware (lesson 19) and the
permission deny middleware (lesson 09) were written with `@wrap_tool_call` on a sync function, so
they had no async version. Earlier lessons never mixed custom middleware with MCP, so no test saw
it. Both are now classes with `wrap_tool_call` and `awrap_tool_call`, and each has an async test
that failed first. The model's answer in the broken run is worth reading too: it blamed "the
warranty system" for an error in our code.

## What can go wrong

| Problem | Cause | Fix |
|---|---|---|
| `FileNotFoundError: x: no .claude-plugin/plugin.json` | Not a plugin folder | Add the manifest |
| `ValueError: x: name 'a' does not match the folder 'x'` | Manifest name and folder differ | Make them the same |
| `FileExistsError: plugin 'x' is already installed` | Installed before | Remove the old copy first |
| `ValueError: MCP server 'x' is in both ...` | Two plugins name a server the same | Rename one server in its `.mcp.json` |
| `Asynchronous implementation of awrap_tool_call is not available` | Sync-only middleware in an async agent | Give the middleware an `awrap_tool_call` |

## Exercises

1. Add a second skill to the plugin (`warranty-lookup`: answer "how long is the warranty on X?").
   Check: after a reinstall, `review()` lists it.
2. Make a second plugin with an MCP server also named `warranty`. Enable both. Check: `merge` refuses.
3. Change the photo hook to also block a photo name that does not end in `.jpg` or `.png`. Write the
   test first.

Next: Part 5, the browser agent. Lesson 21: fetch and search the web.
