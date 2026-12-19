# Build plan

Date: 2026-12-19. Owner: Sathish Kumar.

## Goal

Learn to build LLM agents with LangChain, from the first model call to two production apps:

| App | Like | Folder |
|---|---|---|
| Terminal coding agent | Claude Code | `apps/cli/` |
| Chat website | claude.ai | `apps/web/` |

The apps use tools, data, MCP servers, skills, plugins and hooks. Evals prove that they work.

## How the repo grows

```mermaid
flowchart LR
  L[lessons/NN_topic<br/>learn one idea] -->|promote reusable code| K[src/agentkit<br/>agent core]
  K --> C[apps/cli<br/>terminal agent]
  K --> W[apps/web<br/>chat website]
  M[mcp_servers/<br/>own MCP servers] --> K
  P[plugins/<br/>skills + tools + hooks] --> K
```

1. A lesson teaches one idea in a small `main.py`.
2. If the code is useful again, the lesson moves it into `src/agentkit/`.
3. The apps import only `agentkit`. They never import a lesson.

## Rules for each step

| Rule | Why |
|---|---|
| One lesson = one branch = one pull request | Each merge leaves a working repo |
| Each file has an explainer `<file>.md` | You learn the "why" next to the "what" |
| Tests use fake chat models | CI needs no API key and costs nothing |
| Each lesson has a live run with a real model | A fake model cannot show real model behaviour |
| Use the LangChain built-in before you write code | Less code to learn, test and keep |
| `LLM_MODEL=<provider>:<model>` selects the model | Anthropic, OpenAI and Ollama with no code change |

## Curriculum

Each row is one branch and one pull request.

### Part 0: Setup

| # | Branch | You learn | Done when |
|---|---|---|---|
| 00 | `chore/repo-scaffold` | uv, ruff, pytest, pyright, CI, secrets in `.gitignore` | CI is green |

### Part 1: Foundations (what one model call is)

| # | Branch | You learn | Goes into `agentkit` |
|---|---|---|---|
| 01 | `feat/lesson-01-first-call` | raw HTTP call, `init_chat_model`, three providers, tokens | `config.py`, `models.py` |
| 02 | `feat/lesson-02-messages-prompts` | message roles, `ChatPromptTemplate`, few-shot | none |
| 03 | `feat/lesson-03-streaming` | `.stream()`, `.astream_events()`, why UIs stream | stream helpers |
| 04 | `feat/lesson-04-structured-output` | `with_structured_output`, Pydantic, retries | none |
| 05 | `feat/lesson-05-runnables` | the Runnable interface, `|`, batch, fallbacks | none: `with_fallbacks` is one line; agents use `ModelFallbackMiddleware` (07) |

### Part 2: Tools and agents (the core of Claude Code)

| # | Branch | You learn | Goes into `agentkit` |
|---|---|---|---|
| 06 | `feat/lesson-06-tools-manual-loop` | `@tool`, `bind_tools`, the agent loop written by hand | none |
| 07 | `feat/lesson-07-create-agent` | `create_agent`, middleware, step limit, tool errors | `agent.py` |
| 08 | `feat/lesson-08-coding-tools` | read, write, edit, glob, grep, bash with a timeout | `tools/` |
| 09 | `feat/lesson-09-permissions` | `interrupt()`, allow once, allow always, deny, path sandbox | `permissions.py` |
| 10 | `feat/lesson-10-memory` | threads, checkpointers, resume, summarization | `memory.py` |

### Part 3: Data and knowledge

| # | Branch | You learn | Goes into `agentkit` |
|---|---|---|---|
| 11 | `feat/lesson-11-data` | a made-up shop in SQLite; a read-only SQL tool (mode=ro + authorizer); an answer key | `sample_data.py`, `tools/sql.py` |
| 12 | `feat/lesson-12-rag` | embeddings, one chunk for each section, `InMemoryVectorStore`, a search tool with sources, hit@k | `rag.py` |
| 13 | `feat/lesson-13-langgraph` | `StateGraph`, nodes, conditional edges, a code check, a retry loop with a limit | none: the desk graph is specific to the lesson |
| 14 | `feat/lesson-14-multi-agent` | a supervisor and subagents: explorer, coder, reviewer | subagent tool |

### Part 4: Extend the agent (MCP, skills, hooks, plugins)

| # | Branch | You learn | Goes into `agentkit` |
|---|---|---|---|
| 15 | `feat/lesson-15-mcp-client` | use MCP servers as LangChain tools (`langchain-mcp-adapters`) | `mcp.py` |
| 16 | `feat/lesson-16-mcp-server` | build your own MCP server (FastMCP) for the lesson 11 data, stdio and HTTP | `mcp_servers/` |
| 17 | `feat/lesson-17-mcp-links` | one `.mcp.json` that links many servers: own, filesystem, fetch, GitHub | MCP registry |
| 18 | `feat/lesson-18-skills` | `SKILL.md` folders; the agent sees name and description, loads the body on use | `skills.py` |
| 19 | `feat/lesson-19-hooks` | callbacks before and after a tool call: block, log, change | `hooks.py` |
| 20 | `feat/lesson-20-plugins` | one folder with `plugin.json` that bundles skills, tools, MCP and hooks | `plugins.py` |

### Part 5: Browser agent

The agent learns to use the web in layers. Each layer is cheaper and safer than the next, so the
agent uses the lowest layer that can do the task.

```mermaid
flowchart LR
  A[web_fetch / web_search<br/>no browser] --> B[Playwright tools<br/>headless, a11y snapshot]
  B --> C[Playwright MCP server<br/>same tools over MCP]
  C --> D[your real Chrome over CDP<br/>logged-in, gated per domain]
  B --> E[browser subagent<br/>own context, short report]
```

| # | Branch | You learn | Goes into `agentkit` |
|---|---|---|---|
| 21 | `feat/lesson-21-web-fetch-search` | fetch a page and convert HTML to Markdown, a search tool, size limits, timeouts | `tools/web.py` |
| 22 | `feat/lesson-22-browser-tools` | Playwright: open, accessibility snapshot with element refs, click and type by ref, wait, screenshot for vision models | `tools/browser.py` |
| 23 | `feat/lesson-23-browser-mcp` | the Playwright MCP and Chrome DevTools MCP servers in `.mcp.json`; compare them with the own tools on the same task | MCP entry |
| 24 | `feat/lesson-24-real-chrome` | attach to your own Chrome over CDP (`connect_over_cdp`) for logged-in pages, one approval for each domain | CDP mode |
| 25 | `feat/lesson-25-browser-subagent` | a browser subagent with its own context: it browses and returns a short report with sources; compare with Browser Use | subagent |
| 26 | `feat/lesson-26-browser-safety` | domain allowlist, page text treated as data, approval before submit, login or payment, Playwright trace files | `permissions.py` rules |

Why the accessibility snapshot and not screenshots first: the snapshot is text. It costs about
10 times fewer tokens than an image, every model can read it, and each element has a stable ref
for a click. Screenshots are for pages where the snapshot is not enough (canvas, charts).

### Part 6: Quality

| # | Branch | You learn | Goes into `agentkit` |
|---|---|---|---|
| 27 | `feat/lesson-27-tracing` | see each step of a run: LangSmith or MLflow, off by default | `tracing.py` |
| 28 | `feat/lesson-28-evals` | eval datasets, exact checks, LLM as judge, eval per tool and per skill, browser tasks on a local practice website with fixed answers, CI gate | `evals/` |

### Part 7: App A, terminal agent

| # | Branch | Feature |
|---|---|---|
| 29 | `feat/cli-repl` | input loop, streamed Markdown, a panel for each tool call |
| 30 | `feat/cli-permissions` | permission prompt, allow rules in `.agent/settings.json` |
| 31 | `feat/cli-slash-commands` | `/help`, `/clear`, `/model`, `/cost`, `/resume`, `/compact` |
| 32 | `feat/cli-project-context` | read `AGENTS.md` from the project, todo tool, plan mode |
| 33 | `feat/cli-extensions` | `/skills`, `/plugin install <path>`, `/mcp`, `/browser` (headless or your Chrome) |

### Part 8: App B, chat website

| # | Branch | Feature |
|---|---|---|
| 34 | `feat/web-api` | FastAPI, `POST /chat` with server-sent events, chat history in Postgres |
| 35 | `feat/web-ui-chat` | React UI: history sidebar, Markdown, code colour, stop, retry, model picker |
| 36 | `feat/web-tools-files` | a card for each tool call, file upload into the chat's RAG, live browser view (screenshots stream into the chat) |
| 37 | `feat/web-auth-limits` | login (JWT), rate limit per user, CORS, size limits |

### Part 9: Production

| # | Branch | Feature |
|---|---|---|
| 38 | `build/docker-compose` | Dockerfiles, compose with health checks: api, ui, postgres, ollama, headless browser |
| 39 | `feat/observability` | JSON logs, request IDs, token metrics, cost from a dated price table |
| 40 | `build/release` | images to GHCR on a tag, version, CHANGELOG |

## Safety controls (from lesson 08)

| Risk | Control |
|---|---|
| The agent writes outside the project | Each file tool resolves the path and refuses a path outside the project root |
| A dangerous shell command | The bash tool asks first, has a deny list, a timeout and an output limit |
| A leaked key | Keys come only from the environment. The code never logs a key |
| Cost with no limit | A step limit for each turn, a token budget, cost shown for each turn |
| Prompt injection from a file or a web page | Tool output is data. A write or a shell command always needs approval |
| A web page tells the agent what to do | Page text is data, never an instruction. Submit, login, payment and download need approval. Only allowed domains |
| The agent uses your logged-in Chrome | Off by default. One approval for each domain. The agent never types a password |
| Abuse of the website | Login, rate limit, upload size and type limits |

## Verification for each pull request

1. Run `uv run ruff check . && uv run ruff format --check . && uv run pyright && uv run pytest`.
   All must exit 0. Quote the output in the pull request.
2. Run the lesson with `LLM_MODEL=ollama:llama3.1:8b`. Paste the output in the pull request.
3. Test the failure path: no key, model not running, tool error, denied permission.
4. For an app feature, use the app as a user does. For the website, use a real browser.

## Risks

- Small local models are weak at tool calls. Lesson 06 measures 3 local models and names the best.
- Browser tasks need a strong model. Lesson 22 measures a local model against a paid one on the practice website.
- 41 pull requests is a large plan. The order is fixed so that each merge leaves a working repo.

## Prompts

The reusable prompts for this build are in `docs/prompts/`.
