# `docker/api.Dockerfile`

## What this file does
It builds the image of the agent web API. The image has Python 3.12, the locked packages, and
Chromium for the browser tools. The API runs as a user that is not root. It does not hold a setting or a key. `compose.yaml`
gives those at run time.

## Why it exists
`uv run agent-web` works on your machine because your machine has Python, uv and Chromium. Another
machine has other versions, or none. The image holds the exact versions, so the API runs the same
way on each machine and in a later deploy (lesson 40).

## How to think about it
The simplest version is one stage: `FROM python`, copy the repo, `uv sync`, start. That works, but
the image then holds uv, its cache and the source of each build step.

This file has two stages:

1. **`build`:** uv makes `/app/.venv` from `uv.lock`. The project is installed as a package, not
   as a link to the source (`--no-editable`).
2. **The image that runs:** a clean Python image gets only `/app/.venv`. Then Chromium, then the
   user `agent`.

Measured on 2026-12-19: the image is 3.39 GB on disk (869 MB compressed). The Python packages
(MLflow, LangChain) and Chromium with its libraries are most of it. A first build took 3 min 05 s
and failed (see the table below). The build after the fix took 2 min 21 s.

## Block by block

### Block 1: the build stage and uv

```dockerfile
FROM python:3.12.16-slim-trixie AS build
COPY --from=ghcr.io/astral-sh/uv:0.11.32 /uv /usr/local/bin/uv
# Use the image's Python, copy files into .venv (no links to the cache), and compile .pyc once.
ENV UV_PYTHON_DOWNLOADS=0 UV_LINK_MODE=copy UV_COMPILE_BYTECODE=1
```

- **What:** a slim Debian 13 Python, and the uv binary copied from uv's own image.
- **Why `3.12.16-slim-trixie`:** the exact Python patch and the Debian release. `3.12-slim`
  changes under you when a new patch comes out.
- **Why `uv:0.11.32`:** the same uv that made `uv.lock` on the dev machine.
- **Why `UV_PYTHON_DOWNLOADS=0`:** uv must use the image's Python. A Python that uv downloads
  would be in the build stage only, and the `.venv` would point to it.

### Block 2: packages first, code second

```dockerfile
COPY pyproject.toml uv.lock ./
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --locked --no-dev --no-install-project
COPY README.md ./
COPY src ./src
COPY apps ./apps
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --locked --no-dev --no-editable
```

- **What:** install the packages from the lock file, then copy the code and install the project.
- **Why two steps:** Docker keeps a step if its files did not change. A change in `src/` runs only
  the last step, not the download of all packages.
- **Why `--locked`:** the build fails if `uv.lock` does not match `pyproject.toml`. It never
  changes the lock file in secret.
- **Why `--no-dev`:** pytest, ruff and pyright are not needed to run the API.
- **Why `README.md`:** `pyproject.toml` names it as the readme, so the package build needs it.
- **Why `--mount=type=cache`:** the uv cache stays on the build machine, not in the image.

### Block 3: the image that runs

```dockerfile
FROM python:3.12.16-slim-trixie
ENV PATH=/app/.venv/bin:$PATH \
    PLAYWRIGHT_BROWSERS_PATH=/ms-playwright \
    PYTHONUNBUFFERED=1
COPY --from=build /app/.venv /app/.venv
```

- **What:** the same base image, with the `.venv` from stage 1 first on `PATH`.
- **Why the same base:** the `.venv` points to `/usr/local/bin/python3.12`. It must be at the same
  path in both stages.
- **Why `PYTHONUNBUFFERED=1`:** each log line shows in `docker compose logs` at once.

### Block 4: Chromium

```dockerfile
RUN apt-get update \
    && apt-get install -y --no-install-recommends libatomic1 \
    && playwright install --with-deps chromium \
    && rm -rf /var/lib/apt/lists/*
```

- **What:** Chromium and the system libraries it needs, for the browser tools (lesson 22).
- **Why `libatomic1`:** Playwright runs its own Node binary to install. The slim image does not
  have `libatomic.so.1`, so the first build stopped. See the table below.
- **Why `/ms-playwright`:** the default is the home folder of root. The user `agent` could not
  read it.
- **Why `rm -rf /var/lib/apt/lists/*`:** the package lists are only for `apt-get`. They make the
  image bigger and are old after one day.

### Block 5: the user and the start command

```dockerfile
RUN useradd --create-home --uid 1000 agent \
    && mkdir -p /workspace \
    && chown agent:agent /workspace
USER agent
WORKDIR /workspace
EXPOSE 8000
# 0.0.0.0: other containers must reach the API. `agent-web` listens on 127.0.0.1 only.
# --no-access-log: the app writes one JSON line for each request (lesson 39).
CMD ["uvicorn", "agent_web.app:create_app", "--factory", "--host", "0.0.0.0", "--port", "8000", "--no-access-log"]
```

- **What:** the API runs as `agent` (uid 1000) in `/workspace`, the folder of the file tools.
- **Why not root:** the agent can write files. If a model or a page makes it do something bad, it
  can only change what `agent` can change.
- **Why `uvicorn` and not `agent-web`:** `agent-web` uses `WEB_HOST`, which is `127.0.0.1`. In a
  container, that address is not open to the page container. This line changes no API code.
- **Why `--no-access-log` (lesson 39):** uvicorn's own access line is plain text, with no user
  and no request ID. `logs.py` writes a JSON line with both. Two lines for each request is noise.
- **Why no `--loop` here:** the Windows `SelectorEventLoop` trap of `CLAUDE.md` does not apply.
  The container is Linux, and its default loop works with psycopg.

## What can go wrong

| Symptom | Cause | Fix |
|---|---|---|
| `error while loading shared libraries: libatomic.so.1: cannot open shared object file: No such file or directory` | Playwright's Node needs `libatomic1`; the slim image lacks it | Block 4 installs it first |
| `uv sync --locked` stops in the build | `pyproject.toml` changed, `uv.lock` did not | Run `uv lock`, commit both |
| The page shows 502 and the API log is empty | The API listens on `127.0.0.1` | Keep `--host 0.0.0.0` in `CMD` |

## Try it

1. Run `docker run --rm --entrypoint id agent-web-api:0.1.0`. Check: it prints `uid=1000(agent)`.
2. Run `docker run --rm --entrypoint ls agent-web-api:0.1.0 -a /app`. Check: only `.venv`, no
   `.env`.
