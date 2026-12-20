# agentkit

The reusable agent core. Lessons build it one piece at a time. The apps import only this package.

## Change to file

| Change | File |
|---|---|
| A setting, a default value, a limit | `config.py` |
| How a chat model is created, the provider prefix | `models.py` |
| How an agent is created, its default middleware | `agent.py` |
| Stream text and time to first token | `streaming.py` |
| An agent turn as UI events (text, tool call, result, approval, done) | `events.py` |
| Fake models for tests | `testing.py` |
| A tool | `tools/<tool family>.py` |
| The project-folder guard for file tools | `tools/files.py` (`resolve_inside`) |
| Shell timeout, output limit | `tools/shell.py`, limits in `config.py` |
| Which tool calls are allowed, asked or denied | `permissions.py` |
| Where chats are saved, the thread list, summaries | `memory.py`, settings in `config.py` |
| The sample shop data | `sample_data.py` |
| Read-only SQL, the SQL tools | `tools/sql.py` |
| Split documents, embed them, the search tool | `rag.py`; the embedding model in `models.py` |
| Wrap an agent as a tool (a subagent) | `subagents.py` |
| Use the tools of MCP servers; read `.mcp.json` | `mcp.py` |
| Find skills, the skill menu, load a skill | `skills.py` |
| Hooks before and after tool calls | `hooks.py` |
| `${NAME}` in config files | `expand.py` |
| Plugins: load, review, install, enable, merge | `plugins.py` |
| Serve the local practice website | `practice_site.py` |
| The browser researcher subagent | `researcher.py` |
| Trace agent runs (MLflow) | `tracing.py` |
| Eval cases and the code judges | `evals.py` |

## Rules

- Each file has an explainer `<file>.md` beside it.
- Imports point down: `agent.py` imports `models.py` and `config.py`. `config.py` imports nothing
  from this package.
- A module comes here only when a second user needs it (a lesson and an app, or two lessons).
- Middleware must work in sync **and** async agents: a class with `wrap_tool_call` and
  `awrap_tool_call` (MCP agents are async).

## Added by lesson

| Lesson | Module |
|---|---|
| 01 | `config.py`, `models.py` |
| 03 | `streaming.py` |
| 06 | `testing.py` |
| 07 | `agent.py`, `tools/calculator.py` |
| 08 | `tools/files.py`, `tools/shell.py` |
| 09 | `permissions.py` |
| 10 | `memory.py` |
| 11 | `sample_data.py`, `tools/sql.py` |
| 12 | `rag.py`, `get_embeddings` in `models.py` |
| 14 | `subagents.py` |
| 15 | `mcp.py` |
| 18 | `skills.py` |
| 19 | `hooks.py`, `expand.py`; `run_process` in `tools/shell.py` |
| 20 | `plugins.py` |
| 21 | `tools/web.py` |
| 22 | `tools/browser.py`, `practice_site.py` |
| 25 | `researcher.py` |
| 27 | `tracing.py` |
| 28 | `evals.py` |
| 36 | `split_text`, `format_hits` in `rag.py`; `Policy.ask_if` in `permissions.py`; `Browser.risky`, `Browser.screenshot` |
