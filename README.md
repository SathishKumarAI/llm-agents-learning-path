# llm-agents-learning-path

Learn to build LLM agents with LangChain, from the first model call to two production apps:
a terminal coding agent (like Claude Code) and a chat website (like claude.ai).

You build each part yourself: tools, data, your own MCP server, MCP links, skills, hooks, plugins,
a browser agent and evals. Each file in the repo has an explainer beside it that says what, why, and how to think.

## Quick start

```bash
git clone https://github.com/SathishKumarAI/llm-agents-learning-path
cd llm-agents-learning-path
uv sync                      # installs Python packages from uv.lock
cp .env.example .env         # then set LLM_MODEL (and a key if you use a paid provider)
uv run pytest                # all tests pass with no API key
```

Free and local: install [Ollama](https://ollama.com), run `ollama pull llama3.1:8b`, and keep
`LLM_MODEL=ollama:llama3.1:8b`.

## How to read this repo

1. Read `docs/PLAN.md` for the full path: 41 steps in 10 parts.
2. Do the lessons in order: `lessons/01_.../README.md`, then `main.py`, then `main.py.md`.
3. Each code file `x.py` has `x.py.md` beside it. Read the explainer with the code open.
4. Do the exercises at the end of each explainer.

## Lessons

| # | Lesson | Status |
|---|---|---|
| 00 | Repo setup: uv, tests, CI, explainers | done |
| 01 | [First model call, three providers](lessons/01_first_call/README.md) | done |
| 02 | [Messages and prompts](lessons/02_messages_prompts/README.md) | done |
| 03 | [Streaming](lessons/03_streaming/README.md) | done |
| 04 | [Structured output](lessons/04_structured_output/README.md) | done |
| 05 | [Runnables and fallbacks](lessons/05_runnables/README.md) | done |
| 06 | [Tools and the agent loop by hand](lessons/06_tools_manual_loop/README.md) | done |
| 07 | [`create_agent` and middleware](lessons/07_create_agent/README.md) | done |
| 08 | [Coding tools: read, write, edit, search, shell](lessons/08_coding_tools/README.md) | done |
| 09 | [Permissions: approve, always allow, deny](lessons/09_permissions/README.md) | done |
| 10 | [Memory: threads, resume, summarize](lessons/10_memory/README.md) | done |
| 11 | [Data: SQLite and a read-only SQL tool](lessons/11_data/README.md) | done |
| 12 | [RAG: search a handbook, cite sources](lessons/12_rag/README.md) | done |
| 13 | [LangGraph: your own graph](lessons/13_langgraph/README.md) | done |
| 14 | [Multi-agent: supervisor and subagents](lessons/14_multi_agent/README.md) | done |
| 15 | [MCP client: use tools from MCP servers](lessons/15_mcp_client/README.md) | done |
| 16 | [Build your own MCP server](lessons/16_mcp_server/README.md) | done |
| 17 | [MCP links: one `.mcp.json` for many servers](lessons/17_mcp_links/README.md) | done |
| 18 | [Skills: instructions that load on demand](lessons/18_skills/README.md) | done |
| 19 | [Hooks: code before and after each tool call](lessons/19_hooks/README.md) | done |
| 20 | [Plugins: bundle skills, tools, MCP and hooks](lessons/20_plugins/README.md) | done |
| 21 | [Web fetch and search](lessons/21_web_fetch_search/README.md) | done |
| 22 | [Browser tools with Playwright](lessons/22_browser_tools/README.md) | done |
| 23 | [Browser over MCP](lessons/23_browser_mcp/README.md) | done |
| 24 | [Your own Chrome, one site at a time](lessons/24_real_chrome/README.md) | done |
| 25 | [Browser subagent](lessons/25_browser_subagent/README.md) | done |
| 26 | [Browser safety](lessons/26_browser_safety/README.md) | done |
| 27 | [Tracing](lessons/27_tracing/README.md) | done |
| 28 | [Evals](lessons/28_evals/README.md) | done |
| 29 | [CLI: the REPL](lessons/29_cli_repl/README.md) | done |
| 30 | [CLI: permissions](lessons/30_cli_permissions/README.md) | done |
| 31 | [CLI: slash commands](lessons/31_cli_slash_commands/README.md) | done |
| 32 | [CLI: project context](lessons/32_cli_project_context/README.md) | done |
| 33 | [CLI: extensions](lessons/33_cli_extensions/README.md) | done |
| 34 | [Web API](lessons/34_web_api/README.md) | done |
| 35 | [Web UI: chat](lessons/35_web_ui_chat/README.md) | done |
| 36 | [Web: tools and files](lessons/36_web_tools_files/README.md) | done |
| 37 | [Web: auth and limits](lessons/37_web_auth_limits/README.md) | done |
| 38 | [Docker compose](lessons/38_docker_compose/README.md) | done |
| 39 | [Observability](lessons/39_observability/README.md) | done |
| 40 | [Release](lessons/40_release/README.md) | done |

The full list is in `docs/PLAN.md`.

## Where to change what

| Change | File |
|---|---|
| Dependencies, tool settings | `pyproject.toml` |
| Environment variables | `.env.example` (and your own `.env`) |
| CI steps | `.github/workflows/ci.yml` |
| Curriculum | `docs/PLAN.md` |
| Tech stack and why | `docs/STACK.md` |
| Reusable prompts | `docs/prompts/` |
| Explainer sections | `docs/EXPLAINER-TEMPLATE.md` |
| Make the live runs faster (your choice) | `docs/SPEED.md` |
| Reusable agent code | `src/agentkit/` |
| Our MCP servers | `mcp_servers/` |
| Eval cases and the eval gate | `evals/shop.jsonl`, `evals/run.py` |
| The terminal agent (`uv run agent`) | `apps/cli/` |

## License

MIT
