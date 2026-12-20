# `pyproject.toml`

## What this file does
It is the one configuration file for the Python project. It names the package, lists the
dependencies, and configures the tools: pytest, ruff and pyright.

## Why it exists
Python tools look for `pyproject.toml` first. Without it, `uv sync` cannot install anything, and
each tool needs its own configuration file. One file means one place to look.

## How to think about it
Think of three layers:

1. **What the code needs to run** (`dependencies`). A user of `agentkit` gets these.
2. **What the developer needs** (`dev` group). Test and lint tools. A user does not get these.
3. **How each tool behaves** (`[tool.*]` tables).

The simplest version has only `[project]` with a name. Each other table is there for one reason,
given below. If you cannot give the reason for a line, delete the line.

## Block by block

### Block 1: the project

```toml
[project]
name = "agentkit"
version = "0.1.0"
requires-python = ">=3.12"
```

- **What:** names the package `agentkit`. Lessons and apps write `import agentkit`.
- **Why:** the repo is named for learning, but the code is a library. A short import name is
  easier to type than `llm_agents_learning_path`.
- **How to think:** name the package for what the code is, not for the repo that holds it.

### Block 2: runtime dependencies

```toml
dependencies = [
    "langchain>=1.7",
    "langchain-core>=1.9",
    "langchain-anthropic>=1.9",
    "langchain-openai>=1.8",
    "langchain-ollama>=1.2",
    "python-dotenv>=1.0",
]
```

- **What:** LangChain, one package for each of the three providers, and `python-dotenv`.
- **Why:** LangChain splits each provider into its own package. We install all three so that you
  can change the provider with one environment variable and no install step.
  `python-dotenv` copies `.env` into the environment, where the SDKs read the keys (lesson 01).
- **Why `>=` and not `==`:** the exact versions are in `uv.lock`. The lock file makes every install
  the same. The `>=` here only says the oldest version that the code supports.
- **`python-multipart` (lesson 36):** Starlette needs it to read the upload form. It came before
  only through `mcp` and `mlflow`. Code that imports a package must list it.
- **`pyjwt` and `pwdlib[argon2]` (lesson 37):** signed login tokens and password hashes. Both
  are small and maintained (`docs/STACK.md`). A hand-written token or hash is a classic security
  bug. `pwdlib[argon2]` pulls in `argon2-cffi`.
- **`prometheus-client` (lesson 39):** the official Python client for Prometheus. It writes the
  text format of `GET /metrics`. The JSON logs need no package: stdlib `logging` does it.
- **How to think:** each dependency is code you did not read. Add one only if it removes more
  code than it adds.

### Block 3: developer tools

```toml
[dependency-groups]
dev = [
    "pytest>=8.3",
    "ruff>=0.8",
    "pyright>=1.1.390",
    "httpx>=0.28",
]
```

- **What:** the test runner, the linter and formatter, the type checker, and `httpx` for the API tests.
- **Why:** these three are the "build" for a Python project. CI runs all three.
- **How to think:** a check that is not automatic does not get run. Put each check in CI.

### Block 4: build backend

```toml
[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[tool.hatch.build.targets.wheel]
packages = ["src/agentkit", "apps/cli/agent_cli", "apps/web/api/agent_web"]
```

- **What:** tells `uv` how to install `agentkit` as a package.
- **Why the `src/` folder:** the code is in `src/agentkit/`, not in `agentkit/` at the root. Then a
  test can only import the installed package. It cannot import a file by accident because the
  file is in the current folder.

### Block 5: pytest

```toml
[tool.pytest.ini_options]
addopts = "--import-mode=importlib -q"
testpaths = ["tests", "lessons", "mcp_servers", "evals", "apps"]
```

- **What:** pytest looks for tests in `tests/` and in each lesson folder.
- **Why `importlib` mode:** each lesson has a file named `main.py`. In the default mode, pytest
  sees two modules named `main` and stops with an error. `importlib` mode imports each file by
  its path, so the names do not clash.

### Block 6: ruff and pyright

```toml
[tool.ruff.lint]
select = ["E", "F", "I", "UP", "B", "SIM"]
```

- **What:** the rule groups that ruff checks. `E`/`F`: errors. `I`: import order. `UP`: modern
  syntax. `B`: likely bugs. `SIM`: code that can be simpler.
- **Why not all rules:** too many rules make noise, and people start to ignore the linter.
- pyright uses `basic` mode. It finds wrong types without a type on every line.

```toml
extend-exclude = ["*.md"]
```

- **What:** ruff does not touch Markdown files.
- **Why:** ruff 0.17 also formats Python code blocks inside Markdown. An explainer quotes code
  with its indentation removed, so a wrapped line can fit on one line again. Ruff then joins it,
  and the quote no longer matches the source. Found on lesson 01, 2026-12-19.

### Block 7: the apps (lessons 29 and 34)

```toml
agent = "agent_cli.app:main"
agent-web = "agent_web.app:main"
```

```toml
packages = ["src/agentkit", "apps/cli/agent_cli", "apps/web/api/agent_web"]
```

```toml
known-first-party = ["agentkit", "agent_cli", "agent_web"]
```

- **What:** two commands, `uv run agent` and `uv run agent-web`. The wheel holds the core and the
  two apps. Ruff sorts the three packages as our own code.
- **Why `known-first-party`:** the apps are not in `src/`, so ruff cannot find them from the
  folder layout. Without it, ruff sorts `agent_web` with the third-party imports.
- **Web dependencies (lesson 34):** `fastapi`, `uvicorn`, `langgraph-checkpoint-postgres` and
  `psycopg[binary]`. The `binary` extra brings `libpq`, so the API machine needs no Postgres
  install.

## What can go wrong

| Symptom | Cause | Fix |
|---|---|---|
| `ModuleNotFoundError: agentkit` | You did not run `uv sync` | Run `uv sync` |
| `import file mismatch` in pytest | `--import-mode=importlib` was removed | Put it back |
| `uv sync --locked` fails in CI | You changed this file but did not commit `uv.lock` | Run `uv lock` and commit the lock file |

## Try it

1. Add `"rich>=13"` to `dependencies`. Run `uv sync`. Check: `uv run python -c "import rich"` exits 0.
   Then remove it again and run `uv sync`.
2. Remove `--import-mode=importlib` after lesson 02 exists. Run `uv run pytest`. Read the error.
   Then put the option back.
