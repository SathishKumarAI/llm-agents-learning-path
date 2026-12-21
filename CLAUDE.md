# CLAUDE.md

## Where to look

| Question | File |
|---|---|
| What is the next step? | `STATUS.md` |
| What is the full curriculum? | `docs/PLAN.md` |
| Which library for which job, and why? | `docs/STACK.md` |
| How do I build a lesson? | `docs/prompts/build-lesson.md` |
| What sections does an explainer have? | `docs/EXPLAINER-TEMPLATE.md` |
| What was done and when? | `docs/WORKLOG.md` |
| What did a lesson do with a real model? | That lesson's README, "The live run" |
| How do I make the live runs faster? | `docs/SPEED.md` |
| Why does a file look like this? | `<that file>.md` beside it |
| Which MCP servers exist and how they start | `mcp_servers/README.md` |
| Where is the file upload or the live browser view? | `apps/web/api/agent_web/files.py`, `live.py` |
| Where is the login, a thread's owner, a rate or size limit? | `apps/web/api/agent_web/auth.py`, `accounts.py`, `checks.py`, `limits.py` (lesson 37) |
| Where are the JSON logs, /metrics, a model's price? | `apps/web/api/agent_web/logs.py`, `metrics.py`, `src/agentkit/config.py` PRICES (lesson 39) |
| How do I cut or roll back a release? | `docs/RELEASE.md` |
| How do the containers start? | `compose.yaml`, `docker/` (lesson 38) |
| Where is a part of the web page? | `apps/web/ui/README.md` |
| Where is a part of the web API? | `apps/web/api/agent_web/README.md` |
| Where is a part of the terminal agent? | `apps/cli/agent_cli/README.md` |
| Is the agent still good after a change? | `uv run python evals/run.py <model>` (exit 1 = worse) |

## Rules

- Each code or config file `x` has an explainer `x.md` beside it. `tests/test_explainers.py`
  enforces this. If you change a file, change its explainer in the same commit.
- Tests use fake chat models. For anything with tools, use `agentkit.testing.fake_model`: the
  LangChain fakes raise `NotImplementedError` on `bind_tools`. CI has no key.
- `LLM_MODEL=<provider>:<model>` selects the model. Do not hard-code a model name in a lesson.
- Use the LangChain or LangGraph built-in before you write your own code.
- Lessons never import each other. Reusable code moves into `src/agentkit/`.
- Docs use ASD-STE100. No em dash or en dash.
- One lesson per branch and pull request. Squash merge.

## Checks

CI runs on Linux. For OS-specific code, also run `uv run pyright --pythonplatform Linux`.

```bash
uv run ruff check . && uv run ruff format --check . && uv run pyright && uv run pytest
```

## Traps

- Each lesson has a `main.py`. pytest needs `--import-mode=importlib` (set in `pyproject.toml`).
- On Windows, git can write CRLF. `.gitattributes` forces LF. If a diff shows every line,
  run `git add --renormalize .`.
- No API key is set on the dev machine (2026-12-19). Live runs use Ollama on port 11434.
- `config.py` reads `.env` at import. A test that needs a setting "off" passes it (for example
  `metrics_token=""`); else your `.env` changes the result, and CI (no `.env`) cannot see it.
- `node_modules` is per checkout. In a new checkout or worktree, run `npm ci` in `apps/web/ui`
  first, or `npm run dev` fails with `'vite' is not recognized`.
- `FakeMessagesListChatModel` starts again at reply 1 when its script ends. It does not fail.
- `create_agent` re-raises tool exceptions by default. Use `agentkit.agent.build_agent`, which adds
  `ToolErrorMiddleware` and a model call limit. Middleware that is first in the list is outermost.
- A resume (`Command(resume=...)`) runs on to the next pause, not only the approved call. Change
  the policy before the resume. Interrupts need a checkpointer.
- The first call (and the first batch) in a process is about 2 s slower. Warm up before timing.
- Custom middleware needs `awrap_tool_call` too: a sync-only `@wrap_tool_call` fails in every
  async (MCP) agent with "Asynchronous implementation of awrap_tool_call is not available".
- MCP tools are async only: `await agent.ainvoke(...)`. Keep sessions open with
  `agentkit.mcp.mcp_tools` (a new session per call is about 0.8 s). `mcp` is 1.30 (adapter pin `<2`).
- Browser tests need Chromium: `uv run playwright install chromium`. Snapshot refs change on each
  navigation (`e5` becomes `f1e5`); a ref from an old page fails on purpose.
- LangGraph's default recursion limit is 10007 steps (1.3.5). Bound loops in the state.
- Windows: piped stdout is cp1252 and crashes on model text like `−`. A script that prints
  model output calls `sys.stdout.reconfigure(encoding="utf-8", errors="replace")`.
- Textual reads `[x]` in a `Static` as markup and drops it: `markup=False` for any text that is
  not markup.
- Textual: never name an `App` method `log`; `App.log` is its logger. A script that drives the
  CLI must answer each `ApprovalScreen`, or it waits for ever.
- psycopg async refuses Windows' ProactorEventLoop. Run the web API with `uv run agent-web`, or give
  uvicorn `--loop asyncio:SelectorEventLoop`; tests pass `backend_options={"loop_factory":
  asyncio.SelectorEventLoop}` to `TestClient`.
- A route that yields SSE has already sent 200 when its body runs. Put 409/422 checks in FastAPI
  dependencies.
- Over HTTP, a resume is a new request: give `turn_events` the saved thread's message IDs as
  `seen`, or the paused tool call streams twice.
- `netstat` in this shell does not show every listener. Probe a port with a socket connect.
- On Windows, `json.load(sys.stdin)` reads a pipe as cp1252, so a non-ASCII character like `×`
  turns into two wrong ones. Decode `sys.stdin.buffer` as UTF-8 before you blame the server.
- React effects: write braces. Chromium's `scrollIntoView` returns a Promise, and an arrow
  effect that returns it crashes ("destroy is not a function").
- Web UI checks: `cd apps/web/ui && npm ci && npm run typecheck && npm test && npm run build`.
- MCP sessions (anyio cancel scopes) must close in the asyncio task that opened them. In Textual,
  each worker is its own task: let one holder task own them (`agent_cli/extensions.py`).
- `HumanInTheLoopMiddleware` runs a `when` predicate again on resume. If it then returns False,
  the tool runs even after a reject. A check like a risky-click test must be stable for the page.
- Docker API image: Playwright's own Node needs `libatomic1`, and `python:*-slim` does not have it.
  Install it before `playwright install --with-deps chromium`.
- In a container, localhost is the container itself. `compose.yaml` sets `DATABASE_URL` to
  `postgres:5432` and `OLLAMA_BASE_URL` from `COMPOSE_OLLAMA_URL`; these win over `.env`.
- `docker compose` stops if `POSTGRES_PASSWORD` is empty. Use `-p <name>` for a test run.
- Release: a tag `vX.Y.Z` must match `pyproject.toml` and `apps/web/ui/package.json`, and
  `CHANGELOG.md` needs a `## [X.Y.Z]` section. Check first: `uv run python lessons/40_release/main.py
  vX.Y.Z`. Each `uses:` must be a 40-character SHA (`lessons/40_release/test_main.py`).
- An annotated action tag: `gh api repos/<o>/<r>/git/ref/tags/<t>` gives `.object.type` `tag`.
  Run `gh api repos/<o>/<r>/git/tags/<sha>` and pin its `.object.sha`.
- PyYAML reads a workflow's `on:` key as `True`: use `workflow[True]`.
- The web API does not start without `JWT_SECRET` (32 bytes or more); tests get one from
  `apps/web/api/tests/conftest.py`. A thread ID must come from `POST /threads` (a made-up one is 404).
- FastAPI 0.168 keeps an included router as one `_IncludedRouter` entry in `app.routes`; walk
  `router.routes` too.
- On Windows, Python `Path.write_text` writes CRLF; pass `newline="\n"` when a script edits repo
  files.
- A price goes in `config.PRICES` only with a `checked` date and the provider's URL;
  `tests/test_costs.py` enforces it. No row means "no price", never a guess.
- `PIIMiddleware` checks only the person's messages by default. Pages arrive as tool results:
  pass `apply_to_tool_results=True`.
- A model can report an action that the tool refused (llama3.1:8b: "the 'Buy now' button was
  clicked"). Evals judge the page or tool state, not the answer text.
