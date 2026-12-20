# `compose.yaml`

## What this file does
It starts the whole web app with one command: Postgres, the API, the chat page, and Ollama as an
option. It owns the start order, the health checks, the volumes and the one open port. It does not
own a secret: those come from `.env`.

## Why it exists
Lessons 34 and 35 need three terminals: Postgres in Docker, `uv run agent-web`, and `npm run dev`.
A new person must start each one in the correct order with the correct settings. This file writes
that order down. If you delete it, each person does those steps by hand again.

## How to think about it
The simplest version is three `docker run` commands. Compose adds three things to that:

1. **A network with names.** The API finds Postgres at `postgres:5432`. The page finds the API at
   `api:8000`. No IP address is in the file.
2. **Start order with a health check.** A container that is "started" is not "ready". Postgres
   needs some seconds before it accepts a connection. `condition: service_healthy` waits for the
   real check.
3. **Settings from `.env` at run time.** The images hold code only. The same image runs with your
   key or with no key.

The order is `postgres` (healthy) then `api` (healthy) then `ui`. `docker compose up --wait`
returns only when all three are healthy.

## Block by block

### Block 1: the project name

```yaml
name: agent-web
```

- **What:** the prefix of each container, network and volume, like `agent-web-postgres-1`.
- **Why:** without it, compose uses the folder name. A git worktree has a different folder name,
  so it would make a second database.
- **How to think:** `-p lesson38` on the command line wins over this line. Use it for a test run
  that must not touch your real data.

### Block 2: Postgres

```yaml
  postgres:
    image: postgres:17.12-alpine
    environment:
      POSTGRES_USER: agent
      POSTGRES_DB: agent
      # From .env. Compose stops with this message if it is not set.
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD:?set POSTGRES_PASSWORD in .env}
    volumes:
      - pgdata:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD", "pg_isready", "-U", "agent", "-d", "agent"]
      interval: 5s
      timeout: 3s
      retries: 10
```

- **What:** Postgres 17 with its data in the named volume `pgdata`.
- **Why `17.12-alpine` and not `17-alpine`:** `17-alpine` moves to a new patch release without a
  change in this file. A pinned tag gives the same database on each machine.
- **Why `:?`:** with `${POSTGRES_PASSWORD}`, an empty value gives a database with an empty
  password. With `:?`, compose stops and prints the message.
- **Why a named volume:** `docker compose down` keeps it, so the chats stay. `down -v` removes it.
- **How to think:** `pg_isready` asks the server itself. A port check only shows that a process
  listens, not that it accepts a login.

### Block 3: the API, its image and its settings

```yaml
  api:
    build:
      context: .
      dockerfile: docker/api.Dockerfile
    image: agent-web-api:0.1.0
    # Keys and LLM_MODEL from .env, at run time. The image holds no secret.
    env_file:
      - path: .env
        required: false
```

- **What:** build the image from the repo root, and give it a name with a version.
- **Why `context: .`:** the image needs `pyproject.toml`, `uv.lock`, `src/` and `apps/`. They are
  all under the root. `.dockerignore` keeps `.env` and `.venv` out of the context.
- **Why `required: false`:** a person with no `.env` can still run `docker compose config`. The
  `:?` checks stop the run if a needed value is missing.

### Block 4: the values that must change in a container

```yaml
    environment:
      DATABASE_URL: postgresql://agent:${POSTGRES_PASSWORD:?set POSTGRES_PASSWORD in .env}@postgres:5432/agent
      OLLAMA_BASE_URL: ${COMPOSE_OLLAMA_URL:-http://host.docker.internal:11434}
      WEB_FILES_ROOT: /workspace
      # Signs the login tokens (lesson 37). From .env. Compose stops if it is not set.
      JWT_SECRET: ${JWT_SECRET:?set JWT_SECRET in .env}
    # Linux needs this line for host.docker.internal. Docker Desktop has the name already.
    extra_hosts:
      - host.docker.internal:host-gateway
```

- **What:** four settings that win over the same names in `.env`.
- **`JWT_SECRET` (lesson 37):** the same `:?` rule as `POSTGRES_PASSWORD`. No secret, no start:
  `required variable JWT_SECRET is missing a value: set JWT_SECRET in .env`.
- **Why:** your `.env` says `localhost`. In a container, `localhost` is the container itself. The
  database is at `postgres`, and your own Ollama is at `host.docker.internal`.
- **Why the password is not a literal:** `tests/test_compose.py` fails on a password in this file.
  The URL gets it from `.env` when compose reads the file.
- **How to think:** for each setting, ask "which machine does this name point to?" The answer
  changes when the code moves into a container.

### Block 5: the API's files, start order and health check

```yaml
    volumes:
      - workspace:/workspace
    depends_on:
      postgres:
        condition: service_healthy
    # Python, because the slim image has no curl. /healthz needs no model and no database.
    healthcheck:
      test: ["CMD", "python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/healthz', timeout=2)"]
      interval: 10s
      timeout: 3s
      start_period: 20s
      retries: 3
```

- **What:** the agent reads and writes files in the `workspace` volume. The API waits for a
  healthy Postgres. Then compose asks `/healthz` each 10 s.
- **Why `/healthz`:** it answers with no model call. A check that calls the model is slow, and it
  fails when Ollama is busy.
- **Why `start_period: 20s`:** the API imports LangChain and MLflow at start. A fail in this time
  does not count.

### Block 6: the chat page

```yaml
  ui:
    build:
      context: .
      dockerfile: docker/ui.Dockerfile
    image: agent-web-ui:0.1.0
    # 127.0.0.1 only. The API has a login now (lesson 37), but it sends no TLS: put a TLS proxy
    # in front before you open this port to a network.
    ports:
      - 127.0.0.1:${UI_PORT:-8638}:80
    depends_on:
      api:
        condition: service_healthy
```

- **What:** the only service with a port on your machine. The API and Postgres have no port.
- **Why `127.0.0.1`:** a port with no address is open to your whole network. The API can write
  files, and its login (lesson 37) has no TLS.
- **Why 8638:** 8080 is often in use by another app. Set `UI_PORT` in `.env` for another port.

### Block 7: Ollama, as an option

```yaml
  ollama:
    image: ollama/ollama:0.40.22
    profiles: [ollama]
    volumes:
      - ollama:/root/.ollama
    healthcheck:
      test: ["CMD", "ollama", "list"]
```

- **What:** Ollama in a container. It starts only with `--profile ollama`.
- **Why an option:** most people already run Ollama on the machine, with a GPU and the models
  pulled. A second copy needs its own pull of many GB.
- **Why the API does not depend on it:** a `depends_on` to a service that is not in the active
  profile makes `up` fail. The API reads `COMPOSE_OLLAMA_URL` instead.

## What can go wrong

| Symptom | Cause | Fix |
|---|---|---|
| `required variable POSTGRES_PASSWORD is missing a value: set POSTGRES_PASSWORD in .env` | No password in `.env` or the shell | Add `POSTGRES_PASSWORD=<your value>` to `.env` |
| `up` fails on the port of `ui` | Another app uses port 8638 | Set `UI_PORT` in `.env` |
| A chat fails with `Connection refused` to 11434 | Ollama does not run on the host | Start Ollama, or use `--profile ollama` |
| The API cannot log in after you change the password | The `pgdata` volume keeps the old password | Remove the volume with `docker compose down -v` (this deletes the chats) |

## Try it

1. Run `docker compose config --services` with `POSTGRES_PASSWORD` set. Check: three names, and no
   `ollama`. Add `--profile ollama`. Check: `ollama` is in the list.
2. Remove the `healthcheck` of `api`. Run `uv run pytest tests/test_compose.py`. Check: the test
   names `api`. Put the block back.
