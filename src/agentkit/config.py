"""Settings for the whole repo, read once from the environment and `.env`.

Owns: every setting name and its default value.
Does not own: API keys (the provider SDKs read them from the environment themselves).
"""

import os
from pathlib import Path
from typing import NamedTuple

from dotenv import load_dotenv

# override=False: a variable set in the shell wins over the same name in .env.
load_dotenv(override=False)

DEFAULT_MODEL = "ollama:llama3.1:8b"
LLM_MODEL = os.getenv("LLM_MODEL", DEFAULT_MODEL)
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
# Live runs: how many times the measuring lessons (26, 28) repeat each case. 0 = each lesson's
# own number. Fewer repeats are faster; more repeats give a number you can trust. See docs/SPEED.md.
LIVE_REPEATS = int(os.getenv("LIVE_REPEATS") or 0)
# Tracing (lesson 27): an MLflow tracking URI, like sqlite:///.agent/traces.db. Empty = off.
TRACING_URI = os.getenv("TRACING_URI", "")

# Agent brake: the most model calls in one run. Each call costs time and money.
MAX_MODEL_CALLS = 12

# Coding tools (lesson 08). Limits keep one tool result from filling the model's context.
READ_LIMIT_LINES = 2000
MAX_TOOL_OUTPUT_CHARS = 10_000
MAX_SEARCH_RESULTS = 200
SHELL_TIMEOUT_S = 30
# Folders that list_files and search skip: tool output and dependencies, not the user's code.
SKIP_DIRS = frozenset(
    {
        ".git",
        ".venv",
        "venv",
        "node_modules",
        "__pycache__",
        ".mypy_cache",
        ".pytest_cache",
        ".ruff_cache",
        "dist",
        "build",
    }
)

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


class Price(NamedTuple):
    """USD for each 1M tokens, the day someone read it on the provider's page, and that page."""

    per_in: float
    per_out: float
    checked: str  # YYYY-MM-DD
    source: str


# The price table for /cost (lesson 31) and the web app's cost (lesson 39), by model name prefix.
# Only prices read on the provider's own page go here, with the date. A model with no row has no
# cost: a guessed price is worse than none. Check each row again when its date is old.
ANTHROPIC_PRICES = "https://platform.claude.com/docs/en/about-claude/pricing"
PRICES: dict[str, Price] = {
    "ollama:": Price(0.0, 0.0, "2026-12-19", "local: Ollama runs on your own machine"),
    "anthropic:claude-opus-5-5": Price(4.0, 20.0, "2026-12-19", ANTHROPIC_PRICES),
    "anthropic:claude-sonnet-5-5": Price(2.0, 10.0, "2026-12-19", ANTHROPIC_PRICES),
}
# Summarize old turns past this many tokens; keep the last N messages as they are.
SUMMARY_TRIGGER_TOKENS = 3000
SUMMARY_KEEP_MESSAGES = 6

# Data (lesson 11). The most rows that the SQL tool returns in one result.
MAX_SQL_ROWS = 50

# RAG (lesson 12). Embeddings turn text into vectors; search returns the TOP_K closest chunks.
EMBED_MODEL = os.getenv("EMBED_MODEL", "ollama:nomic-embed-text")
# From the repo root, not the current folder: an MCP client may start us from anywhere.
HANDBOOK_PATH = Path(__file__).resolve().parents[2] / "data" / "handbook"
RAG_TOP_K = 3

# Hooks (lesson 19). A hook that runs longer than this is stopped, and the tool call is blocked.
HOOK_TIMEOUT_S = 10

# Web (lesson 21). Wikimedia and most sites ask for a User-Agent with contact details.
WEB_USER_AGENT = (
    "llm-agents-learning-path/0.1 (https://github.com/SathishKumarAI/llm-agents-learning-path)"
)
WEB_TIMEOUT_S = 15
MAX_FETCH_BYTES = 3_000_000  # stop reading a page after 3 MB
SEARCH_RESULTS = 5

# Browser (lesson 22). SETTLE_MS: wait after an action, so a page's own scripts can update it.
BROWSER_TIMEOUT_MS = 10_000
BROWSER_SETTLE_MS = 500
# A click on an element whose name has one of these words needs the person's yes (lesson 26).
RISKY_WORDS = ("buy", "pay", "order", "checkout", "purchase", "delete", "remove", "send",
               "transfer", "confirm", "cancel", "subscribe")  # fmt: skip

# Web API (lesson 34). DATABASE_URL: Postgres for chat history, like
# postgresql://user:password@localhost:5432/agent. Empty = in memory, lost on restart.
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

# Web tools and files (lesson 36). An upload is untrusted: a size limit, a type list, and its text
# is data for search_files, never a path on disk. Text and Markdown only: no PDF parser is a
# dependency, and a PDF parser is a big attack surface for a small lesson.
UPLOAD_MAX_BYTES = 1_000_000
UPLOAD_SUFFIXES = (".md", ".markdown", ".txt")
UPLOAD_MAX_FILES = 20  # for each thread: each file costs embedding time and memory
UPLOAD_CHUNK_CHARS = 1500  # a long section is cut into chunks of this size before embedding
# The web agent's browser: the only sites it may open, as "host:port", comma separated. Empty =
# none. Example for the practice site: WEB_BROWSER_SITES=127.0.0.1:8765
WEB_BROWSER_SITES = [s.strip() for s in os.getenv("WEB_BROWSER_SITES", "").split(",") if s.strip()]
# The live view: a JPEG of the page after each browser action. Small, because it goes in the
# stream as base64: 800 x 500 at quality 50 measured 9 kB to 14 kB on the practice site.
BROWSER_VIEWPORT = (800, 500)
SCREENSHOT_QUALITY = 50
# Each user has their own browser (issue #49). Chromium uses about 100 MB or more, so a browser
# with no use for this time stops. The next browser call starts a new page.
WEB_BROWSER_IDLE_S = 600
# The multipart form around the file (boundary, headers) is small. A body larger than the file
# limit plus this is refused before it is read.
UPLOAD_FORM_OVERHEAD = 10_000

# Web auth and limits (lesson 37). JWT_SECRET signs the access tokens. It has no default: the
# API does not start without it. Make one with this command:
#   python -c "import secrets; print(secrets.token_urlsafe(48))"
JWT_SECRET = os.getenv("JWT_SECRET", "")
JWT_MIN_SECRET_BYTES = 32  # HS256 uses SHA-256: RFC 7518 asks for a key of 256 bits or more
JWT_ALGORITHM = "HS256"
JWT_TTL_S = 15 * 60  # an access token is good for 15 minutes; then the page asks for a login
# POST /auth/register on or off. Off ("0") after you made your own user on a shared machine.
WEB_REGISTER = os.getenv("WEB_REGISTER", "1") != "0"
USERNAME_PATTERN = r"^[a-z0-9_.-]{3,40}$"  # lower case only, so "Ada" and "ada" are not two users
PASSWORD_MIN_CHARS = 12
PASSWORD_MAX_CHARS = 128  # Argon2 hashes any length; a cap stops a 1 MB password from costing CPU
# Rate limits, for each process (a token bucket in memory). BURST requests at once, then one
# more each 60 / PER_MIN seconds. Turns and uploads count; reads do not.
TURN_BURST = 5
TURN_PER_MIN = 10
# Login and register attempts, for each user name: this slows a password guesser.
LOGIN_BURST = 5
LOGIN_PER_MIN = 5
RATE_MAX_KEYS = 10_000  # past this many names, the full buckets are dropped (memory)
# Size limits. A JSON body larger than this is refused before it is read (413). The upload route
# has its own limit (UPLOAD_MAX_BYTES). A message longer than MESSAGE_MAX_CHARS gets a 422.
WEB_MAX_BODY_BYTES = 64_000
MESSAGE_MAX_CHARS = 8_000
# CORS: the origins that may call the API from another site, comma separated. Empty = none. The
# page uses the same origin (the Vite proxy, nginx), so it needs none.
WEB_CORS_ORIGINS = [o.strip() for o in os.getenv("WEB_CORS_ORIGINS", "").split(",") if o.strip()]

# Observability (lesson 39). LOG_LEVEL for the web API's JSON logs. METRICS_TOKEN: the bearer
# token that a Prometheus scraper sends to GET /metrics. Empty = /metrics is off (404).
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
METRICS_TOKEN = os.getenv("METRICS_TOKEN", "")
REQUEST_ID_HEADER = "x-request-id"
REQUEST_ID_MAX_CHARS = 64  # a longer or odd ID from the client is replaced, so logs stay clean
# Histogram buckets in seconds: a request can be 1 ms (a read) or minutes (a local model turn).
REQUEST_SECONDS_BUCKETS = (0.005, 0.025, 0.1, 0.5, 1, 2.5, 5, 10, 30, 60, 120, 300)
