# Lesson 33: the terminal agent, part 5: extensions

## Goal

At the end of this lesson, you can:

1. Give the terminal agent skills, plugins, MCP servers and a browser, from the project folder.
2. Install a plugin safely: review first, enable second.
3. Keep the app working when one MCP server is broken.
4. Hold MCP sessions open in one asyncio task, and know why.

## Concept

Lessons 17 to 22 built each extension as a library. This lesson plugs them into the CLI.

| Command | What it does | Built in |
|---|---|---|
| `/skills` | Lists the skills that the agent can load | Lesson 18 (`agentkit.skills`) |
| `/plugin install <path>` | Copies a plugin, **disabled**, and shows every command it would run | Lesson 20 (`PluginRegistry`, `review()`) |
| `/plugin enable <name>` | Loads its skills, hooks and MCP servers, and builds a new agent | Lessons 19, 20 |
| `/mcp` | Lists servers and their tools, or why a server did not start | Lesson 17 (`mcp_tools`) |
| `/browser on`, `off` | A headless Chromium for the agent: public sites only | Lessons 21, 22, 26 |

```mermaid
flowchart LR
  F[".agent/skills, .agent/plugins, .mcp.json"] --> L["extensions.load()"]
  L --> O["open_servers(): one holder task"]
  O --> A["make_agent(..., ext): tools + skills prompt + hooks"]
  C["/plugin enable, /browser"] --> L
```

| Rule | Why |
|---|---|
| A plugin is installed disabled | It runs commands on your machine. You read them first |
| Each MCP server starts alone | One broken server must not take the others down |
| One task opens and closes the MCP sessions | anyio cancel scopes must close in the task that opened them |
| Skill tools and browser reads run with no question | They only read. Clicks, typing, writes and commands still ask |
| Risky browser clicks are refused | The CLI cannot ask yet from the browser's own thread |

## Code walk

| File | What changed |
|---|---|
| `apps/cli/agent_cli/extensions.py` | `Extensions`, `load`, `open_servers`, `close` |
| `apps/cli/agent_cli/commands.py` | `/skills`, `/plugin`, `/mcp`, `/browser` |
| `apps/cli/agent_cli/app.py` | `reload_extensions`; `make_agent(..., ext)` with tools, skills prompt and hooks |
| `src/agentkit/permissions.py` | Skill tools in the default allow list and in `READ_ONLY_TOOLS` |
| `apps/cli/tests/test_extensions.py` | Skills, the plugin flow with a real MCP server, a broken server, the browser switch |

## Run it

```bash
cd your/project
uv run --project <this repo> agent ollama:qwen38-27b
/plugin install <this repo>/lessons/20_plugins/plugins/warranty-desk
/plugin enable warranty-desk
/mcp
How many years of warranty does a bike frame have?
/browser on
Open https://example.com and tell me the page title.
```

### The live run, 2026-12-21

Windows 11, `ollama:qwen38-27b`, the app headless (`run_test`) in a new project folder. The script
typed each line and answered "y" to each approval question.

| Line | Time | Result |
|---|---|---|
| `/plugin install .../warranty-desk` | 6.2 s | `Installed, NOT enabled. It would run:` and the review |
| `/plugin enable warranty-desk` | 2.4 s | `Plugin warranty-desk enabled. Tools: 4 from extensions.` |
| `/mcp` | 0.5 s | `- warranty: 2 tools: warranty_years, warranty_file_claim` |
| "How many years of warranty does a bike frame have?" | 23.5 s | Asked `Allow warranty_years?`. Panel `ok warranty_years {"part": "frame"}`. Answer: "A bike frame has a **10-year** warranty." (the server has `"frame": 10`) |
| `/browser on` | 2.0 s | `Browser on: public sites; open and read run, clicks and typing ask.` |
| "Open https://example.com and tell me the page title and the first sentence." | 10.9 s | No question. Panel `ok browser_open`. Answer: "Page title: Example Domain", and the first sentence of the page |

The MCP tool asked first, because it does not only read. Exercise 3 removes that question.

### What the tests found

| Found | Fix |
|---|---|
| `RuntimeError: Attempted to exit cancel scope in a different task than it was entered in` | The sessions opened in a `/plugin` worker and closed in `on_unmount`. One holder task now owns them |
| A failed holder task could leave `open_servers` waiting for ever | `finally: ready.set()` |

## What can go wrong

| Problem | Cause | Fix |
|---|---|---|
| `MCP server x did not start: ...` | A wrong command, a missing program, a bad URL | Fix `.mcp.json`; `/mcp` shows the first line of the error |
| `MCP server 'x' is in .mcp.json and in a plugin` | Two servers with one name | Rename one; nothing is loaded until it is fixed |
| `FileExistsError: plugin 'x' is already installed` | `/plugin install` twice | Delete the folder in `.agent/plugins/` to install again |
| The browser refuses a "Buy now" click | Risky clicks are refused in the CLI | Do it yourself, or build the exercise below |

## Exercises

1. Let the person approve a risky click: pass `confirm_action` that asks the Textual app from the
   browser's thread with `app.call_from_thread`.
2. Add `/browser chrome <cdp-url>` with lesson 24's per-site question.
3. Allow MCP tools that declare `readOnlyHint` (lesson 16) to run with no question.

Next: Part 8, the website, starts with lesson 34.
