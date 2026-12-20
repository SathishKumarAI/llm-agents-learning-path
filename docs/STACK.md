# Tech stack

Date: 2026-12-19. Versions are the latest on PyPI or npm on that date. The exact versions in use
are in `uv.lock` and, later, in `apps/web/ui/package-lock.json`.

## Rules for a choice

| Rule | Why |
|---|---|
| Use the LangChain or LangGraph built-in first | Less code to learn, test and keep |
| Use an open standard where one exists (MCP, AG-UI, OpenTelemetry) | You can change one side without the other |
| Local and free by default, paid by one setting | You can do each lesson with no API key |
| A package must have a release in the last 6 months | A stale package can block an upgrade |
| Add a package in the lesson that needs it, not before | Each dependency is code that you did not read |

## Agent core

| Need | Choice | Version | Why this one |
|---|---|---|---|
| Model interface | `langchain` (`init_chat_model`) | 1.7.0 | One interface for 30 providers |
| Providers | `langchain-anthropic`, `langchain-openai`, `langchain-ollama` | 1.9.1, 1.8.11, 1.2.0 | Anthropic, OpenAI, local Ollama |
| Agent loop | `langchain.agents.create_agent` | 1.7.0 | The standard loop, built on LangGraph |
| Agent controls | LangChain prebuilt middleware | 1.7.0 | `HumanInTheLoopMiddleware`, `ToolCallLimitMiddleware`, `ModelRetryMiddleware`, `ModelFallbackMiddleware`, `SummarizationMiddleware`, `PIIRedactionMiddleware`. Policy goes in code, not only in the prompt |
| Graphs, state, interrupts | `langgraph` | 1.3.5 | Nodes, edges, `interrupt()` for approvals |
| Memory | `langgraph-checkpoint-sqlite`, `langgraph-checkpoint-postgres` | 3.2.0, 3.3.0 | SQLite for the CLI, Postgres for the website |
| Planning, files, subagents | `deepagents` (`create_deep_agent`) | 0.7.53 | Lessons 13 and 14 build these by hand first, then compare with `deepagents` |

## Data and knowledge

| Need | Choice | Version | Why this one |
|---|---|---|---|
| Sample data | SQLite (stdlib) | | A small app database. DuckDB (SQL on CSV and Parquet) is not used yet: no lesson needs it (2026-12-19) |
| Text splitting | `langchain-text-splitters` | 1.2.0 | Chunks by tokens and by Markdown headings |
| Vector store (lessons, CLI) | `InMemoryVectorStore` (in `langchain_core`) + `numpy` | 2.5.5 | No server, no extra package. Chroma was not needed (2026-12-19) |
| Vector store (website) | Postgres with `pgvector` | | One database for chats and vectors |
| Embeddings | Ollama `nomic-embed-text`, or the provider's model | | Local and free by default |
| Web page to text | `trafilatura` | 2.4.0 | Takes the main text and drops menus and ads |

## MCP, skills, plugins

| Need | Choice | Version | Why this one |
|---|---|---|---|
| MCP specification | 2025-11-25 in practice (see the next row); 2026-07-28 is the newest | | The 2026-07-28 revision is stateless, but it needs `mcp` 2.x |
| MCP client in LangChain | `langchain-mcp-adapters` | 0.3.2 | MCP tools become LangChain tools. It needs `mcp>=1.24,<2`, so `uv` installs `mcp` 1.30.0 (measured in lesson 15) |
| Own MCP server | `mcp` (official Python SDK, `mcp.server.fastmcp.FastMCP`) | 1.30.0 | The reference SDK, the same version as the client. `mcp` 2.x and `fastmcp` 4.x wait until the adapters support them |
| Skills | Folders with `SKILL.md` (same layout as Claude Code skills) | | Only the name and description go in the prompt. The body loads on use |
| Plugins | A folder with `plugin.json`: skills, tools, MCP config, hooks | | Same idea as Claude Code plugins |

## Browser

| Need | Choice | Version | Why this one |
|---|---|---|---|
| Browser tools | `playwright` (Python) | 1.66.1 | Accessibility snapshot with element refs: text, not pixels |
| Browser over MCP | `@playwright/mcp` 0.0.88, `chrome-devtools-mcp` 1.17.0 | | Run with `--headless --isolated`; DevTools also `--no-usage-statistics --no-performance-crux`. Lesson 23: 25 and 38 tools cost 9 to 16 times our tokens; keep only the tools you need |
| Real Chrome | Playwright `connect_over_cdp` | | Your logged-in browser, off by default |

### Is there something better than Playwright?

Not as a base. The main AI browser tools are built on Playwright, and add a model on top.
Each one fits a different job (web search, 2026-12-19):

| Tool | What it is | Best for | Cost |
|---|---|---|---|
| Playwright | Browser control library | Exact, repeatable steps; tests | Free, same result each run |
| Playwright MCP | Playwright as MCP tools, snapshot with refs | Give an agent a browser | Free |
| Chrome DevTools MCP | Chrome DevTools as MCP tools | Debug: console, network, performance | Free |
| Browser Use | Python agent on Playwright; the model picks each click | Open goals ("find the cheapest flight") | Model tokens for each step; results change from run to run |
| Stagehand | TypeScript SDK on Playwright with `act`, `extract`, `observe` | Fixed scripts with a few AI steps | Model tokens only for AI steps |

So this course uses Playwright as the base, and compares:

- Step 23: Playwright MCP and Chrome DevTools MCP, on the same task as the own tools.
- Step 25: the own browser subagent against Browser Use, on the practice website. Measured: both
  5/5; Browser Use 42.3 s against 28.2 s. Browser Use 1.0 defaults to a cloud browser (an API key,
  pages on their servers); `Browser("chromium")` runs locally.

Stagehand is TypeScript, and this course is Python, so it is not used.

The usual browser failure is a ref that is old after the page changes. The fix is a new
snapshot, then a retry. Lesson 22 tests this.

## Quality

| Need | Choice | Version | Why this one |
|---|---|---|---|
| Tracing | `mlflow` tracing (local), LangSmith (optional) | 3.18.2 | MLflow runs on your machine with no account |
| Evals | pytest checks for the trajectory, `openevals` for LLM as judge | 0.2.6 | Grade the path (which tools, which order, how many steps) and the end state, not only the answer |

How the evals work (lesson 28): code checks first, then an LLM judge, then a human looks at a
sample. Start with 20 to 50 tasks, taken from real failures. Do not require one exact tool order
when other orders are also correct. `agentevals` was not used: no release since 2025-07-24.

## Apps

| Need | Choice | Version | Why this one |
|---|---|---|---|
| Terminal UI | `textual` with `rich` | 8.2.8, 15.0.0 | A full terminal app: panels, key bindings, live updates |
| Web API | `fastapi`, `uvicorn` | 0.168.3, 0.58.0 | Async, typed, server-sent events |
| Agent to UI events | AG-UI protocol (`ag-ui-langgraph`, `@ag-ui/client`) | 0.1.0, 1.0.5 | Text, tool calls, state and interrupts (approvals) as standard events |
| Database | Postgres 17, `sqlalchemy` 2.1, `alembic`, `psycopg` 3 | 2.1.10, 1.20.1, 3.3.10 | One database for users, chats, checkpoints and vectors |
| Auth | `pyjwt`, `pwdlib` (Argon2) | 2.15.1, 0.4.2 | Small, maintained libraries |
| Logs and metrics | stdlib `logging` (JSON), `prometheus-client` | 0.27.0 | No log package needed; the official Prometheus client (lesson 39) |
| Front end | React 19, Vite 8, TypeScript, Tailwind CSS 4, shadcn/ui, TanStack Query | 19.3.1, 8.4.4, 7.1.2, 4.3.5, 5.108.9 | Modern, fast, typed. Catppuccin Mocha theme |

Why AG-UI and not the Vercel AI SDK stream: the backend is Python (LangGraph), and the website
must show approval prompts. AG-UI has an interrupt event and a LangGraph adapter. The AI SDK
stream is best when the backend is also TypeScript.

## Deploy

| Need | Choice |
|---|---|
| Containers | Docker, `docker compose`: api, ui, postgres, ollama, headless browser |
| CI | GitHub Actions: ruff, pyright, pytest, evals, UI build |
| Images | GitHub Container Registry (GHCR), built on a version tag |

## Sources (read 2026-12-19)

- LangChain prebuilt middleware: https://docs.langchain.com/oss/python/langchain/middleware/built-in
- MCP 2026-07-28 specification: https://blog.modelcontextprotocol.io/posts/2026-07-28/
- Playwright MCP: https://playwright.dev/mcp/introduction
- Browser tools compared: https://www.nxcode.io/resources/news/stagehand-vs-browser-use-vs-playwright-ai-browser-automation-2026
- Browser tools for agents: https://fastcrw.com/blog/browser-automation-ai-agents
- Agent evaluation practice: https://www.morphllm.com/ai-agent-evaluation
- Agent UI streaming protocols: https://www.reactify-solutions.com/articles/ag-ui-protocol-generative-ui-2026
- Package versions: pypi.org and npmjs.com on 2026-12-19

Each lesson checks the library API in its installed version before it uses it. If this file and
the installed library disagree, the library wins, and this file gets a fix.
