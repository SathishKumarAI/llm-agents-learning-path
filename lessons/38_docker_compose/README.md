# Lesson 38: the web app in containers

## Goal

At the end of this lesson, you can:

1. Build a small image with a multi-stage Dockerfile: one stage builds, one stage runs.
2. Start Postgres, the API and the chat page with one command, in the correct order.
3. Use health checks, so that each service waits until the one before it is ready.
4. Keep each secret in `.env` and out of each image.
5. Test the compose rules with pytest and no Docker.

## Concept

Lessons 34 and 35 need three terminals. Compose starts the same three programs in containers. Only
the page container has a port on your machine. nginx in it sends the page, and it proxies `/api` to
the API, like the Vite dev server did.

```mermaid
flowchart LR
  B[browser] -->|127.0.0.1:8638| U[ui: nginx]
  U -->|/api/... to api:8000/...| A[api: uvicorn + agent]
  A -->|postgres:5432| P[(postgres: pgdata volume)]
  A -->|host.docker.internal:11434| H[Ollama on your machine]
  A -.->|--profile ollama: ollama:11434| O[ollama: models volume]
  E[.env] -.->|at run time| A
  E -.->|POSTGRES_PASSWORD| P
```

The start order comes from the health checks:

```mermaid
sequenceDiagram
  participant C as docker compose up --wait
  participant P as postgres
  participant A as api
  participant U as ui
  C->>P: start
  P-->>C: pg_isready: healthy
  C->>A: start (depends_on postgres: service_healthy)
  A-->>C: GET /healthz 200: healthy
  C->>U: start (depends_on api: service_healthy)
  U-->>C: GET / 200: healthy
  Note over C: --wait returns here
```

### What each choice gives you

| Choice | The other way | Why this one |
|---|---|---|
| Two stages in each Dockerfile | One stage | uv, Node and the caches stay out of the image that runs |
| `condition: service_healthy` | `depends_on: [postgres]` | "Started" is not "ready". The API would fail its first connection |
| Secrets from `.env` at run time | `ENV` or `ARG` in a Dockerfile | A value in a layer stays in the image, and an image can go to a registry |
| Exact tags like `postgres:17.12-alpine` | `postgres:17-alpine` or `latest` | The same versions on each machine, until you change the file |
| nginx proxies `/api` | The API sends the page | The page and the API have one origin, so no CORS, as in lesson 35 |
| Only `ui` has a port, on `127.0.0.1` | A port for each service | The API can write files and has no login yet |
| Ollama in a profile | Ollama always in compose | Most people run Ollama on the machine, with the models already pulled |
| Chromium in the API image | A separate browser container | The browser tools of lesson 22 start Chromium in the same process |

## Code walk

| File | What it does |
|---|---|
| `compose.yaml` | Four services, health checks, start order, three named volumes, one port |
| `docker/api.Dockerfile` | uv builds `.venv` in stage 1. Stage 2 adds Chromium and the user `agent` |
| `docker/ui.Dockerfile` | Node builds `dist/` in stage 1. Stage 2 is nginx with `dist/` |
| `docker/nginx.conf` | `/api/` to `http://api:8000/`, no buffering for server-sent events, `index.html` for other paths |
| `.dockerignore` | `.env`, `.venv`, `node_modules`, `.agent` and caches never go into a build |
| `.env.example` | `POSTGRES_PASSWORD`, `COMPOSE_OLLAMA_URL`, `UI_PORT` |
| `tests/test_compose.py` | 6 tests: health checks, `service_healthy`, pinned tags, no literal secret, `.dockerignore` |

Each file has a `<file>.md` explainer beside it.

The API code did not change. The image starts `uvicorn` with `--host 0.0.0.0`, because
`agent-web` listens on `127.0.0.1` only. The Windows `SelectorEventLoop` trap does not apply: the
container is Linux.

## Run it

Put a password in `.env` first. Then, from the repo root:

```bash
docker compose up --build --wait     # build, start, wait until all are healthy
curl http://127.0.0.1:8638/api/healthz
# open http://127.0.0.1:8638
docker compose logs api
docker compose down                  # stop; the chats stay in the pgdata volume
```

With Ollama in a container, set `COMPOSE_OLLAMA_URL=http://ollama:11434` in `.env`, then:

```bash
docker compose --profile ollama up --build --wait
docker compose exec ollama ollama pull llama3.1:8b
```

### The checks that ran, 2026-12-19

Windows 11, Docker 29.6.2. No model was called.

| Check | Result |
|---|---|
| `docker compose config --quiet` with `POSTGRES_PASSWORD` set | exit 0 |
| `docker compose config --quiet` with no `POSTGRES_PASSWORD` | exit 1, with the message in the next section |
| `docker compose --profile ollama config --services` | `postgres`, `api`, `ollama`, `ui` |
| `docker compose build api` | 2 min 21 s. `agent-web-api:0.1.0`: 3.39 GB on disk, 869 MB content |
| `docker compose build ui` | 26 s. `agent-web-ui:0.1.0`: 114 MB on disk, 30.5 MB content |
| `docker compose -p lesson38 up -d --wait` | 34.6 s. postgres, api, ui: `(healthy)` |
| `curl http://127.0.0.1:8638/api/healthz` | `{"status":"ok","history":"postgres"}`, 200 |
| `curl http://127.0.0.1:8638/` | 200, 443 bytes, `<title>Agent chat</title>` |
| `GET /api/models`, `POST /api/threads`, `GET /api/threads` | 200 `["ollama:llama3.1:8b"]`, 201 with an `id`, 200 `[]` |
| `GET /some/page` (a page path, no file) | 200 (`index.html`) |
| `id` in the API image | `uid=1000(agent) gid=1000(agent) groups=1000(agent)` |
| `ls -a /app` in the API image | `.venv` only, no `.env` |
| Chromium in the API image, as `agent` | `chromium 161.0.8219.4`, a page title read back |
| `docker compose -p lesson38 down -v` | containers, network and volumes of `lesson38` removed |

### The live run, 2026-12-21

Windows 11, Docker 29.6.2, `docker compose -p lessonlive`, Ollama on the host. Chromium on
http://127.0.0.1:8638. The times are from Enter to the state on the page.

| Check | Result |
|---|---|
| `up --build --wait`, a new build | 292 s. postgres, api, ui: healthy |
| `llama3.1:8b`, "What is 6*7?": first token, done | 8.88 s, 8.91 s. Answer "42" |
| `qwen38-27b`, "What is the capital of France?": first token, done | 16.46 s, 16.53 s. Answer "Paris" |
| `down`, then `up --wait` | 22 s. The users and chats are still there (lesson 37 has the checks) |
| `--profile ollama up -d --wait ollama` | 918 s, most of it the download of `ollama/ollama:0.40.22` (8.56 GB on disk). Healthy |
| `ollama pull qwen3:0.6b` in the container, then a call from the API container with `OLLAMA_BASE_URL=http://ollama:11434` | 4.0 s, "Ready! 😊". The container has no GPU here, so a large model is slow |

The first token and the end of the turn are almost at the same time: these short answers come in
one or two chunks. Most of the time is the model, not nginx.

## What can go wrong

| Symptom (as seen) | Cause | Fix |
|---|---|---|
| `error while loading shared libraries: libatomic.so.1: cannot open shared object file: No such file or directory` | Playwright runs its own Node to install Chromium. `python:3.12.16-slim-trixie` has no `libatomic1` | `apt-get install libatomic1` before `playwright install --with-deps chromium` |
| `required variable POSTGRES_PASSWORD is missing a value: set POSTGRES_PASSWORD in .env` | No password in `.env` or the shell | Put `POSTGRES_PASSWORD=<your value>` in `.env` |
| Port 8080 was in use on the dev machine by another app | 8080 is a common port | The default is 8638. Set `UI_PORT` for another one |

More rows are in the explainer of each file.

## Exercises

1. Change `pgdata` to a new name in `compose.yaml` and run `up --wait` again. Check: `GET
   /api/threads` is `[]`, because a new volume is a new database.
2. Remove `proxy_buffering off;` from `docker/nginx.conf` and rebuild `ui`. Send a long question.
   Check: the answer comes in large blocks, not token by token. Put the line back.
3. Add `docker compose build` and `docker compose config` as a CI job. Check: the job is green, and
   a `latest` tag makes `tests/test_compose.py` fail first.
