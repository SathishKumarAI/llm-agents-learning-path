# Changelog

All notable changes to this project are in this file. The format is
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/). The versions follow
[Semantic Versioning](https://semver.org/spec/v2.0.0.html). The version is in `pyproject.toml`.
To cut a release, read `docs/RELEASE.md`.

## [Unreleased]

## [0.1.0] - 2026-12-24

The first version. It holds the scaffold, lessons 01 to 40, and the release workflow. Lessons 33
and 36 to 39 also ran live with Ollama on 2026-12-21; the results are in their READMEs.

### Added

- Scaffold: the uv project `agentkit`, CI (ruff, pyright, pytest), and an explainer `<file>.md`
  beside each code file, which `tests/test_explainers.py` enforces.
- Part 1, model basics:
  - 01: a first model call. 02: messages and few-shot prompts.
  - 03: streaming with `agentkit.streaming`. 04: structured output with a repair loop.
  - 05: runnables: pipe, batch, parallel and fallbacks.
- Part 2, tools and agents:
  - 06: a manual agent loop with a safe `ast` calculator.
  - 07: `agentkit.agent.build_agent` on `create_agent`, with error and call limit middleware.
  - 08: file and shell tools with a path guard. 09: `agentkit.permissions` (allow, ask, deny).
- Part 3, memory and data:
  - 10: SQLite checkpoints and compaction in `agentkit.memory`.
  - 11: read-only SQL tools on a made-up bike shop. 12: RAG on a handbook, with sources.
  - 13: a LangGraph desk graph. 14: subagents as tools in `agentkit.subagents`.
- Part 4, extensions:
  - 15: an MCP client. 16: an own FastMCP server. 17: `.mcp.json` links to 3 servers.
  - 18: skills from `SKILL.md`. 19: hooks in Claude Code's `hooks.json` format.
  - 20: plugins with a registry.
- Part 5, browser agent:
  - 21: web fetch and search with an address guard.
  - 22: Playwright tools with an accessibility snapshot.
  - 23: Playwright MCP and Chrome DevTools MCP, compared.
  - 24: a running Chrome over CDP, with site approval. 25: a browser researcher subagent.
  - 26: browser safety. Risky clicks need a yes. Traces and PII masks.
- Part 6, quality:
  - 27: MLflow tracing to local SQLite.
  - 28: evals with code and LLM judges, and a gate that exits 1 below its minimum.
- Part 7, the terminal agent `uv run agent` on Textual:
  - 29: the REPL. 30: approvals and saved "always" rules.
  - 31: slash commands `/help /clear /model /cost /resume /compact`.
  - 32: `AGENTS.md` context, a todo list and plan mode.
  - 33: `/skills`, `/plugin install|enable|disable`, `/mcp` and `/browser` in the CLI.
- Part 8, the web:
  - 34: a FastAPI API `uv run agent-web` with server-sent events, approvals and Postgres history.
  - 35: a React chat page in `apps/web/ui`, with a model picker.
  - 36: file upload into each chat's search, a live browser view, risky clicks through approvals.
  - 37: login with JWT (Argon2id passwords), thread owners, rate and size limits, CORS, a login
    page.
- Part 9, production:
  - 38: `compose.yaml` with postgres, api, ui (nginx) and an optional ollama, all with health
    checks; `docker/api.Dockerfile` and `docker/ui.Dockerfile`.
  - 39: JSON logs with request IDs, Prometheus `/metrics` behind `METRICS_TOKEN`, and the cost of
    each turn from a dated price table.
- Release (lesson 40): `.github/workflows/release.yml` runs the CI checks on a `v*.*.*` tag,
  pushes the api and ui images to GHCR, and makes a GitHub Release from this file.
- `docs/SPEED.md`: the speed settings that the learner can choose, each with its cost.

### Fixed

- MCP sessions opened in one Textual worker and closed in another raised a cancel scope error.
  One holder task now owns them (lesson 33).
- The shell timeout did not stop the command. It now kills the process tree (lesson 08).
- A SQL `ATTACH` made a new file in read-only mode. An authorizer now denies it (lesson 11).
- The hook and permission middleware were sync only and failed in every async (MCP) agent
  (lesson 20).
- A resume streamed the paused tool call two times, in the CLI (lesson 30) and over HTTP
  (lesson 34). The saved thread's message IDs now count as seen.
- The test "metrics are off by default" failed when the developer's `.env` set `METRICS_TOKEN`.
  It now sets the token itself (lesson 39).
- All web users shared one browser page and its live view. Each user now has their own browser,
  stopped after `WEB_BROWSER_IDLE_S` with no turn (#49).
- All web users' file tools read one `WEB_FILES_ROOT`. Each user now has `<root>/<user ID>` (#50).
- The lesson 24 Chrome test failed under load: Chrome took up to 57 s to exit after a kill, and
  the wait was 10 s. It is now 120 s (#51).
