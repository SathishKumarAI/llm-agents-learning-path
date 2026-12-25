# `src/agentkit/config.py`

## What this file does
It reads the settings once, from the shell environment and from `.env`. Each other file imports
the settings from here.

## Why it exists
If each file reads `os.getenv("LLM_MODEL")` with its own default, the defaults drift. One file
gives one name and one default for each setting.

## How to think about it
A setting has three sources, in this order of priority:

1. A variable in the shell (`LLM_MODEL=... uv run ...`).
2. A line in `.env`.
3. The default in this file.

Keys are a special case. The provider SDKs read `ANTHROPIC_API_KEY` and `OPENAI_API_KEY` from the
environment themselves. So this file does not touch keys. A key that no code handles cannot be
logged by mistake.

## Block by block

### Block 1: load `.env`

```python
from dotenv import load_dotenv

load_dotenv(override=False)
```

- **What:** copies each line of `.env` into `os.environ`.
- **Why `python-dotenv` and not `pydantic-settings`:** the SDKs read keys from `os.environ`.
  `pydantic-settings` reads `.env` into a Python object, but does not put the values in
  `os.environ`. Then `ChatAnthropic` would not find the key. The first plan named
  `pydantic-settings`; this was found when the lesson was built.
- **Why `override=False`:** a value set in the shell wins. Then you can test another model for one
  run with no edit to `.env`.

### Block 2: the settings

```python
DEFAULT_MODEL = "ollama:llama3.1:8b"
LLM_MODEL = os.getenv("LLM_MODEL", DEFAULT_MODEL)
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
```

- **What:** the model name and the Ollama address.
- **Why plain module constants and not a class:** two settings need no class. If the web app
  (step 34) needs validation, a class can replace these lines then.
- **How to think:** add a setting here only when code reads it. A setting nobody reads is a lie
  in the docs.

```python
# Live runs: how many times the measuring lessons (26, 28) repeat each case. 0 = each lesson's
# own number. Fewer repeats are faster; more repeats give a number you can trust. See docs/SPEED.md.
LIVE_REPEATS = int(os.getenv("LIVE_REPEATS") or 0)
```

- **What:** the learner chooses speed or certainty. `or 0` also reads an empty `LIVE_REPEATS=` as
  "not set", where `int("")` would fail.

```python
# Tracing (lesson 27): an MLflow tracking URI, like sqlite:///.agent/traces.db. Empty = off.
TRACING_URI = os.getenv("TRACING_URI", "")
```

- **What:** where `agentkit.tracing.enable_tracing()` sends traces. Empty: it does nothing, and
  `mlflow` (3.4 s to import) is never imported.

### Block 3: the agent brake

```python
# Agent brake: the most model calls in one run. Each call costs time and money.
MAX_MODEL_CALLS = 12
```

- **What:** the default `run_limit` for `build_agent` (lesson 07).
- **Why a constant and not an environment variable:** nobody needs to change it for one run yet.
  A constant in this file is still one place to change it.

### Block 4: coding tool limits

```python
# Coding tools (lesson 08). Limits keep one tool result from filling the model's context.
READ_LIMIT_LINES = 2000
MAX_TOOL_OUTPUT_CHARS = 10_000
MAX_SEARCH_RESULTS = 200
SHELL_TIMEOUT_S = 30
```

- **What:** the size and time limits of the file and shell tools.
- **Why 10,000 characters:** about 2,500 tokens. A few tool results fit in the context of a small
  local model; one huge result does not crowd out the task.
- **Why 30 s:** long enough for a test suite of a small project, short enough that a stuck command
  does not stop the agent for long.

`SKIP_DIRS` lists the folders that `list_files` and `search` skip (`.git`, `.venv`,
`node_modules`, caches, `dist`, `build`). They hold tool output and dependencies, not the user's code.

### Block 5: memory

```python
# Memory (lesson 10). The SQLite file is gitignored (*.sqlite): it holds private chats.
MEMORY_PATH = Path(".agent") / "memory.sqlite"
# The CLI's folder in a project (lesson 33): skills/, plugins/, plugins.json live here.
CLI_HOME = Path(".agent")
# MCP servers of a project, in Claude Code's .mcp.json format (lesson 17).
MCP_CONFIG_FILE = ".mcp.json"
# The CLI's project settings: the allow rules saved with "always" (lesson 30).
CLI_SETTINGS_PATH = Path(".agent") / "settings.json"
# The project's own instructions for agents (lesson 32), read from the project root, and a cap
# so a huge file cannot fill the context.
PROJECT_PROMPT_FILE = "AGENTS.md"
PROJECT_PROMPT_MAX_CHARS = 20_000
...
# Summarize old turns past this many tokens; keep the last N messages as they are.
SUMMARY_TRIGGER_TOKENS = 3000
SUMMARY_KEEP_MESSAGES = 6
```

- **`PRICES`:** see Block 14 (lesson 39 made it a dated table).
- **`PROJECT_PROMPT_FILE`, `PROJECT_PROMPT_MAX_CHARS` (lesson 32):** `AGENTS.md` is the shared name
  that many coding agents read. 20,000 characters is about 5,000 tokens: room for real rules, not
  a whole manual.
- **`CLI_HOME`, `MCP_CONFIG_FILE` (lesson 33):** the CLI's own folder in a project, and the MCP file
  name that Claude Code also uses, so one `.mcp.json` works for both.
- **`CLI_SETTINGS_PATH`:** relative to the project folder that the CLI starts in. It is not
  gitignored: like Claude Code's `.claude/settings.json`, a team can share its allow rules.
- **Why 3000 tokens:** small local models have a context of about 8000 tokens. Compaction at 3000
  leaves room for the system prompt, tool schemas and a long tool result.
- **Why keep 6 messages:** the last few turns hold the current task. A summary of them would lose
  the exact text the agent is working on.

### Block 6: data

```python
# Data (lesson 11). The most rows that the SQL tool returns in one result.
MAX_SQL_ROWS = 50
```

- **Why 50:** enough rows to answer most questions by eye, few enough to fit in a small context.
  The tool says how many rows it left out, so the model can ask for a `COUNT` instead.

### Block 7: RAG

```python
# RAG (lesson 12). Embeddings turn text into vectors; search returns the TOP_K closest chunks.
EMBED_MODEL = os.getenv("EMBED_MODEL", "ollama:nomic-embed-text")
# From the repo root, not the current folder: an MCP client may start us from anywhere.
HANDBOOK_PATH = Path(__file__).resolve().parents[2] / "data" / "handbook"
RAG_TOP_K = 3
```

- **Why `HANDBOOK_PATH` is from the repo root:** lesson 16's MCP server can be started by any
  client, from any folder. The first version, `Path("data") / "handbook"`, only worked in the repo.
- **Why `RAG_TOP_K = 3`:** in lesson 12, one question found its answer at rank 2. With 1, it would
  be lost. More than about 5 adds text that is not relevant, and costs tokens.

### Block 8: hooks

```python
# Hooks (lesson 19). A hook that runs longer than this is stopped, and the tool call is blocked.
HOOK_TIMEOUT_S = 10
```

- **Why 10 s:** a hook runs on every matching tool call. A slow hook slows the whole agent. 10 s is
  enough for a formatter or a scanner on one file.

### Block 9: web

```python
# Web (lesson 21). Wikimedia and most sites ask for a User-Agent with contact details.
WEB_USER_AGENT = (
    "llm-agents-learning-path/0.1 (https://github.com/SathishKumarAI/llm-agents-learning-path)"
)
WEB_TIMEOUT_S = 15
MAX_FETCH_BYTES = 3_000_000  # stop reading a page after 3 MB
SEARCH_RESULTS = 5
```

- **Why the repo URL in the User-Agent:** Wikimedia answered 403 to a User-Agent with no contact.
  A public project URL is a contact that does not expose anyone's email address.
- **Why 3 MB:** the Python page on Wikipedia is about 1 MB of HTML. 3 MB fits real pages and stops
  a huge download.

### Block 10: browser

```python
# Browser (lesson 22). SETTLE_MS: wait after an action, so a page's own scripts can update it.
BROWSER_TIMEOUT_MS = 10_000
BROWSER_SETTLE_MS = 500
```

- **Why 500 ms:** the practice site's product table appears 300 ms after load.
- **Why a 10 s timeout:** a click on an element that never appears must fail, not wait for ever.

```python
RISKY_WORDS = ("buy", "pay", "order", "checkout", "purchase", "delete", "remove", "send",
               "transfer", "confirm", "cancel", "subscribe")  # fmt: skip
```

- **What (lesson 26):** a click on an element whose text has one of these whole words needs the
  person's yes. Too many questions ("Order history") is the safe side of the trade.

### Block 11: web API

```python
DATABASE_URL = os.getenv("DATABASE_URL", "")
# The folder that holds the web agent's files: each user has <root>/<user ID> (issue #50).
# Writes in it need the person's yes.
WEB_FILES_ROOT = Path(os.getenv("WEB_FILES_ROOT", "."))
WEB_HOST = "127.0.0.1"  # local only: `agent-web` is for one machine. Compose has its own host
WEB_PORT = 8000
THREAD_TITLE_CHARS = 60  # the first question, cut to this length, is the thread's title
# The models that the web UI's picker offers (lesson 35), comma separated. LLM_MODEL is first.
_EXTRA_MODELS = [name.strip() for name in os.getenv("WEB_MODELS", "").split(",") if name.strip()]
WEB_MODELS = list(dict.fromkeys([LLM_MODEL, *_EXTRA_MODELS]))  # no name twice, order kept
```

- **What (lesson 34):** where the web API keeps chats, which folder its file tools see, and where
  it listens.
- **Why `DATABASE_URL` is empty by default:** tests and a first run need no Postgres. Empty means
  an in-memory history, which is lost when the server stops.
- **Why `127.0.0.1`:** `agent-web` is for one machine. The login of lesson 37 sends passwords
  with no TLS, and all users share the agent's files. On `0.0.0.0`, the whole network could try.
- **Why `WEB_MODELS` is a list that the server sets (lesson 35):** the UI's model picker can only
  pick a name from it. A browser that sends any model name could make the server load any model.
  `dict.fromkeys` removes a name that is in the list two times and keeps the order.

### Block 12: web tools and files

```python
UPLOAD_MAX_BYTES = 1_000_000
UPLOAD_SUFFIXES = (".md", ".markdown", ".txt")
UPLOAD_MAX_FILES = 20  # for each thread: each file costs embedding time and memory
UPLOAD_CHUNK_CHARS = 1500  # a long section is cut into chunks of this size before embedding
WEB_BROWSER_SITES = [s.strip() for s in os.getenv("WEB_BROWSER_SITES", "").split(",") if s.strip()]
BROWSER_VIEWPORT = (800, 500)
SCREENSHOT_QUALITY = 50
WEB_BROWSER_IDLE_S = 600
UPLOAD_FORM_OVERHEAD = 10_000
```

- **What (lesson 36):** the limits of an upload, the sites that the web agent's browser may open,
  and the size of each live view frame.
- **Why text and Markdown only:** no PDF parser is a dependency. A parser for an untrusted binary
  format is a big attack surface for a small lesson.
- **Why `WEB_BROWSER_SITES` is empty by default:** an agent on a web page must not browse the web
  by default. Name each site that you trust, as `host:port`.
- **Why 800 x 500 at quality 50:** each frame goes through the stream as base64. Measured on the
  practice site (2026-12-19): 9,373 to 13,691 bytes for each JPEG.
- **Why `WEB_BROWSER_IDLE_S`:** each user has their own browser (issue #49), and Chromium uses
  100 MB or more. A browser with no turn for 10 minutes stops; the next call starts a new page.
- **Why `UPLOAD_FORM_OVERHEAD`:** the multipart form adds a boundary and headers around the file.
  A body larger than the limit plus this is refused before it is read.

### Block 13: login and limits (lesson 37)

```python
JWT_SECRET = os.getenv("JWT_SECRET", "")
JWT_MIN_SECRET_BYTES = 32  # HS256 uses SHA-256: RFC 7518 asks for a key of 256 bits or more
JWT_ALGORITHM = "HS256"
JWT_TTL_S = 15 * 60  # an access token is good for 15 minutes; then the page asks for a login
```

- **What:** the key that signs the login tokens, its least size, the one algorithm that the API
  accepts, and how long a token lives.
- **Why no default:** a default secret in a public repo is a known secret. Anyone could sign a
  token for any user. `Tokens()` refuses an empty or short value, so the API does not start.
- **Why 15 minutes:** a stolen token works only until it expires. There is no refresh token yet:
  the page asks for the password again. That is the simple version; a refresh token is the next step.

```python
TURN_BURST = 5
TURN_PER_MIN = 10
# Login and register attempts, for each user name: this slows a password guesser.
LOGIN_BURST = 5
LOGIN_PER_MIN = 5
```

- **What:** a token bucket for each user (turns and uploads) and for each login name. Five at
  once, then one each 6 s (turns) or each 12 s (logins).
- **Why reads do not count:** opening a thread makes three requests. A limit on reads would hit
  a person who only clicks around.

```python
WEB_MAX_BODY_BYTES = 64_000
MESSAGE_MAX_CHARS = 8_000
# CORS: the origins that may call the API from another site, comma separated. Empty = none. The
# page uses the same origin (the Vite proxy, nginx), so it needs none.
WEB_CORS_ORIGINS = [o.strip() for o in os.getenv("WEB_CORS_ORIGINS", "").split(",") if o.strip()]
```

- **Why 64,000 bytes:** 8,000 characters are 32,000 bytes at most in UTF-8, plus the JSON around
  them. A control character in JSON is 6 bytes (`\u0000`), so there is room for that too.
- **Why CORS is empty by default:** the page and the API share one origin through the proxy. No
  other site needs to call the API, so no other site may.

### Block 14: the dated price table (lesson 39)

```python
ANTHROPIC_PRICES = "https://platform.claude.com/docs/en/about-claude/pricing"
PRICES: dict[str, Price] = {
    "ollama:": Price(0.0, 0.0, "2026-12-19", "local: Ollama runs on your own machine"),
    "anthropic:claude-opus-5-5": Price(4.0, 20.0, "2026-12-19", ANTHROPIC_PRICES),
    "anthropic:claude-sonnet-5-5": Price(2.0, 10.0, "2026-12-19", ANTHROPIC_PRICES),
}
```

- **What:** USD for each 1M tokens in and out, by model name prefix. Each row has the day the
  price was read, and the page. `agentkit.costs` uses it for the CLI's `/cost` and the web
  app's `done` event.
- **Why a date and a source:** prices change. A number with no date looks right for ever. With a
  date, a reader sees that `2026-12-19` is old, and the URL says where to check again.
- **Why only these rows (2026-12-19):** both prices were read on Anthropic's pricing page that day.
  Claude Haiku 5.5 has two prices, by prompt length, so one row would be wrong for some prompts.
  `openai:gpt-5-mini` (in `.env.example`) is not on OpenAI's pricing page today, so it has no row.
- **Why base prices only:** cache reads, batch and US-only inference change the price. The table
  gives the plain price. The cost is a good estimate, not the bill.
- **`tests/test_costs.py`** fails on a row with no source, or a `checked` date in the future.

```python
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
METRICS_TOKEN = os.getenv("METRICS_TOKEN", "")
REQUEST_ID_HEADER = "x-request-id"
REQUEST_ID_MAX_CHARS = 64  # a longer or odd ID from the client is replaced, so logs stay clean
```

- **What (lesson 39):** the level of the JSON logs, the scraper's key for `GET /metrics` (empty =
  off), and the request ID rules.

## What can go wrong

| Symptom | Cause | Fix |
|---|---|---|
| `.env` value is ignored | The same name is set in the shell | Run `echo $LLM_MODEL`, then unset it |
| A test sees your `.env` model | The test reads `config.LLM_MODEL` | Use `monkeypatch.setattr(config, "LLM_MODEL", ...)` |

## Try it

1. Run `LLM_MODEL=ollama:qwen2.5-coder:14b uv run python -c "from agentkit import config; print(config.LLM_MODEL)"`.
   Check: it prints the shell value, not the `.env` value.
