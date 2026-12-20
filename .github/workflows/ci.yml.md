# `.github/workflows/ci.yml`

## What this file does
It tells GitHub Actions to run the four Python checks, and the web UI checks (lesson 35), on each
push to `main` and on each pull request.

## Why it exists
A check that you must remember to run is a check that you will forget. CI runs it each time, on a
clean machine. "It works on my machine" stops being an argument.

## How to think about it
CI is the same commands you run locally, on a new Linux machine. If a step passes on your laptop
and fails in CI, your laptop has something that the repo does not have. Find it.

## Block by block

### Block 1: when it runs

```yaml
on:
  push:
    branches: [main]
  pull_request:
```

- **What:** each pull request, and each push to `main` (the squash merge).
- **Why not on each branch push:** the pull request already runs it. Two runs for one push is waste.

### Block 2: the machine

```yaml
- uses: actions/checkout@v4
- uses: astral-sh/setup-uv@v6
  with:
    python-version: "3.12"
- run: uv sync --locked
```

- **What:** gets the code, installs `uv` and Python 3.12, installs the exact locked dependencies.
- **Why `--locked`:** if `pyproject.toml` and `uv.lock` disagree, the step fails. Without it, CI
  could install different versions than your laptop, and a bug could hide.

### Block 2b: a browser for the browser tests

```yaml
# The browser tests (lesson 22) need Chromium and its system libraries.
- run: uv run playwright install --with-deps chromium
```

- **What:** downloads Chromium and installs the Linux libraries it needs.
- **Why `--with-deps`:** a fresh Ubuntu runner lacks some libraries that Chromium needs to start.

### Block 3: the checks

```yaml
- run: uv run ruff check .
- run: uv run ruff format --check .
- run: uv run pyright
- run: uv run pytest
```

- **What:** lint, format, types, tests. Each step stops the run if it fails.
- **Why this order:** the fast, cheap checks first. A lint error fails in 2 s, before the tests.
- **Why no API key:** tests use fake chat models from `langchain_core`. CI never calls a real
  model. Then CI is free, fast, and cannot leak a key.

### Block 4: the web UI job (lesson 35)

```yaml
ui:
  runs-on: ubuntu-latest
  defaults:
    run:
      working-directory: apps/web/ui
  steps:
    - uses: actions/checkout@v4
    - uses: actions/setup-node@v4
      with:
        node-version: "24"
        cache: npm
        cache-dependency-path: apps/web/ui/package-lock.json
    - run: npm ci
    - run: npm run typecheck
    - run: npm test
    - run: npm run build
```

- **What:** installs the exact packages of `package-lock.json`, then types, Vitest, and the build.
- **Why a second job:** it needs no Python and no Chromium. Two jobs run at the same time.
- **Why `npm ci` and not `npm install`:** `npm ci` fails if `package.json` and the lock file
  disagree. It is the npm form of `uv sync --locked`.
- **Why the build is a check:** Vite finds an import that does not exist, which a test that does
  not import the file can miss.

## What can go wrong

| Symptom | Cause | Fix |
|---|---|---|
| `ruff format --check` fails | Code not formatted | Run `uv run ruff format .` and commit |
| `uv sync --locked` fails | `uv.lock` not committed | Run `uv lock`, commit `uv.lock` |
| `npm ci` fails: "package.json and package-lock.json ... are not in sync" | A package was added without `npm install` | Run `npm install` in `apps/web/ui`, commit both files |
| Tests pass locally, fail in CI | A test needs a file or key that only your machine has | Make the test create what it needs |

## Try it

1. Open a pull request. Open the "Checks" tab. Check: four green steps after `uv sync`.
