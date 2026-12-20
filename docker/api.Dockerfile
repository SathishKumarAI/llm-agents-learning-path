# The agent web API image (lesson 38). Build from the repo root: see compose.yaml.
# Owns: the Python packages, Chromium for the browser tools, the non-root user, the start command.
# Does not own: settings or keys (compose.yaml passes them at run time from .env).

# Stage 1: uv builds the virtual environment. uv and the build cache stay in this stage.
FROM python:3.12.16-slim-trixie AS build
COPY --from=ghcr.io/astral-sh/uv:0.11.32 /uv /usr/local/bin/uv
# Use the image's Python, copy files into .venv (no links to the cache), and compile .pyc once.
ENV UV_PYTHON_DOWNLOADS=0 UV_LINK_MODE=copy UV_COMPILE_BYTECODE=1
WORKDIR /app
# The packages first, the code second: a code change does not install the packages again.
COPY pyproject.toml uv.lock ./
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --locked --no-dev --no-install-project
COPY README.md ./
COPY src ./src
COPY apps ./apps
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --locked --no-dev --no-editable

# Stage 2: the image that runs. Only the .venv comes from stage 1.
FROM python:3.12.16-slim-trixie
ENV PATH=/app/.venv/bin:$PATH \
    PLAYWRIGHT_BROWSERS_PATH=/ms-playwright \
    PYTHONUNBUFFERED=1
COPY --from=build /app/.venv /app/.venv
# Chromium and its system libraries need root (apt). The browser goes to a shared folder.
# libatomic1 first: Playwright's own Node needs it, and the slim image does not have it.
RUN apt-get update \
    && apt-get install -y --no-install-recommends libatomic1 \
    && playwright install --with-deps chromium \
    && rm -rf /var/lib/apt/lists/*
RUN useradd --create-home --uid 1000 agent \
    && mkdir -p /workspace \
    && chown agent:agent /workspace
USER agent
WORKDIR /workspace
EXPOSE 8000
# 0.0.0.0: other containers must reach the API. `agent-web` listens on 127.0.0.1 only.
# --no-access-log: the app writes one JSON line for each request (lesson 39).
CMD ["uvicorn", "agent_web.app:create_app", "--factory", "--host", "0.0.0.0", "--port", "8000", "--no-access-log"]
