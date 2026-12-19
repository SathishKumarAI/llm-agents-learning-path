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
| 05 | `feat/lesson-05-runnables` | the Runnable interface, `|`, batch, fallbacks | model with fallback |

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
| 11 | `feat/lesson-11-data` | a sample SQLite database, CSV and docs; a read-only SQL tool | `data/`, `tools/sql.py` |
| 12 | `feat/lesson-12-rag` | embeddings, chunks, Chroma, a retriever tool, citations | `rag.py` |
| 13 | `feat/lesson-13-langgraph` | `StateGraph`, nodes, conditional edges, plan then act | graph agent |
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

### Part 5: Quality

| # | Branch | You learn | Goes into `agentkit` |
|---|---|---|---|
| 21 | `feat/lesson-21-tracing` | see each step of a run: LangSmith or MLflow, off by default | `tracing.py` |
| 22 | `feat/lesson-22-evals` | eval datasets, exact checks, LLM as judge, eval per tool and per skill, CI gate | `evals/` |

### Part 6: App A, terminal agent

| # | Branch | Feature |
|---|---|---|
| 23 | `feat/cli-repl` | input loop, streamed Markdown, a panel for each tool call |
| 24 | `feat/cli-permissions` | permission prompt, allow rules in `.agent/settings.json` |
| 25 | `feat/cli-slash-commands` | `/help`, `/clear`, `/model`, `/cost`, `/resume`, `/compact` |
| 26 | `feat/cli-project-context` | read `AGENTS.md` from the project, todo tool, plan mode |
| 27 | `feat/cli-extensions` | `/skills`, `/plugin install <path>`, `/mcp` |

### Part 7: App B, chat website

| # | Branch | Feature |
|---|---|---|
| 28 | `feat/web-api` | FastAPI, `POST /chat` with server-sent events, chat history in Postgres |
| 29 | `feat/web-ui-chat` | React UI: history sidebar, Markdown, code colour, stop, retry, model picker |
| 30 | `feat/web-tools-files` | a card for each tool call, file upload into the chat's RAG |
| 31 | `feat/web-auth-limits` | login (JWT), rate limit per user, CORS, size limits |

### Part 8: Production

| # | Branch | Feature |
|---|---|---|
| 32 | `build/docker-compose` | Dockerfiles, compose with health checks: api, ui, postgres, ollama |
| 33 | `feat/observability` | JSON logs, request IDs, token metrics, cost from a dated price table |
| 34 | `build/release` | images to GHCR on a tag, version, CHANGELOG |

## Safety controls (from lesson 08)

| Risk | Control |
|---|---|
| The agent writes outside the project | Each file tool resolves the path and refuses a path outside the project root |
| A dangerous shell command | The bash tool asks first, has a deny list, a timeout and an output limit |
| A leaked key | Keys come only from the environment. The code never logs a key |
| Cost with no limit | A step limit for each turn, a token budget, cost shown for each turn |
| Prompt injection from a file or a web page | Tool output is data. A write or a shell command always needs approval |
| Abuse of the website | Login, rate limit, upload size and type limits |

## Verification for each pull request

1. Run `uv run ruff check . && uv run ruff format --check . && uv run pyright && uv run pytest`.
   All must exit 0. Quote the output in the pull request.
2. Run the lesson with `LLM_MODEL=ollama:llama3.1:8b`. Paste the output in the pull request.
3. Test the failure path: no key, model not running, tool error, denied permission.
4. For an app feature, use the app as a user does. For the website, use a real browser.

## Risks

- Small local models are weak at tool calls. Lesson 06 measures 3 local models and names the best.
- 35 pull requests is a large plan. The order is fixed so that each merge leaves a working repo.

## Prompts

The reusable prompts for this build are in `docs/prompts/`.
