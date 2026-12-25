# Lesson 37: the web app, part 4: login and limits

## Goal

At the end of this lesson, you can:

1. Hash a password with Argon2id and log a user in with a short-lived JWT.
2. Give each thread an owner, and answer 404 for a thread of another user.
3. Choose 401, 403 or 404 on purpose.
4. Limit each user with a token bucket (429 and `Retry-After`), and limit the size of a body.
5. Keep CORS off, and know why the page does not need it.
6. Keep a token in the browser, and know the XSS trade.

## Concept

Before this lesson, anyone who reached the API could read every chat and run the agent. Now
each request carries a token, and each thread has an owner.

```mermaid
sequenceDiagram
  participant B as browser
  participant A as API
  participant D as accounts (Postgres or memory)
  B->>A: POST /auth/login {"name", "password"}
  A->>D: the user and its Argon2 hash
  A-->>B: 200 {"access_token": JWT, "expires_in": 900}
  B->>A: POST /threads/{id}/messages + Authorization: Bearer JWT
  Note over A: current_user: signature and expiry (401)
  A->>D: owner of {id}
  Note over A: own_thread: not yours (404)
  Note over A: turn_budget: too fast (429 + Retry-After)
  A-->>B: event: text ... event: done
```

The order of the checks for one turn:

```mermaid
flowchart LR
  R[request] --> S{body over 64,000 bytes?}
  S -->|yes| E413[413]
  S -->|no| T{valid token?}
  T -->|no| E401[401]
  T -->|yes| O{your thread?}
  O -->|no| E404[404]
  O -->|yes| L{token in your bucket?}
  L -->|no| E429[429 + Retry-After]
  L -->|yes| P{thread paused?}
  P -->|yes| E409[409]
  P -->|no| OK[stream the turn]
```

### Which status, and why

| Status | When | Why this code, not another |
|---|---|---|
| 401 | No token, a bad or expired token, a wrong password | "Who are you?" Log in, then try again |
| 403 | `POST /auth/register` while `WEB_REGISTER=0` | The server knows the request and refuses it for everyone |
| 404 | A thread of another user, or no such thread | A 403 would tell the caller that the ID exists |
| 409 | A taken name; a message to a paused thread | The request clashes with the state |
| 411, 413 | A body with no length; a body over the limit | Refused before the server reads it |
| 422 | A message over 8,000 characters; a weak password | The body breaks a rule |
| 429 | Too many turns, or too many logins for one name | The `Retry-After` header says how long to wait |

### What each choice gives you

| Choice | The other way | Why this one |
|---|---|---|
| `pwdlib` with Argon2id | `bcrypt`, or SHA-256 | Argon2id is the OWASP first choice. A plain hash is fast, so it is fast to guess |
| A JWT for 15 minutes | A session table | No read for each request. The trade: a token works until it expires |
| No default `JWT_SECRET` | A secret in the code | A secret in a public repo lets anyone sign a token |
| 404 for another user's thread | 403 | Do not tell a caller which IDs exist |
| A token bucket in memory | Redis | One process needs no server. Two processes get two buckets |
| A body limit as ASGI middleware | A dependency | FastAPI reads the JSON body before any dependency runs |
| CORS off | `allow_origins=["*"]` | The page uses one origin through the proxy. No other site needs the API |
| `sessionStorage` for the token | A variable, `localStorage`, an `HttpOnly` cookie | A reload keeps the chat; closing the tab ends it. See `session.ts.md` |

## Code walk

| File | What it does |
|---|---|
| `apps/web/api/agent_web/auth.py` | Argon2id hashes, `Tokens` (PyJWT HS256), `current_user`, `/auth/register`, `/auth/login` |
| `apps/web/api/agent_web/accounts.py` | `web_users` and `web_threads` in Postgres, or two dicts in memory |
| `apps/web/api/agent_web/limits.py` | `TokenBucket`, the 429, `BodyLimit` (413, 411) |
| `apps/web/api/agent_web/checks.py` | Moved from `app.py`: the bodies and the checks; new: `own_thread`, `turn_budget` |
| `apps/web/api/agent_web/app.py` | The secret at start, the middleware, the auth router, an owner for each new thread |
| `apps/web/api/agent_web/threads.py` | `list_threads` shows only the user's own threads |
| `src/agentkit/config.py` | `JWT_*`, `WEB_REGISTER`, the name and password rules, `TURN_*`, `LOGIN_*`, the sizes, `WEB_CORS_ORIGINS` |
| `apps/web/ui/src/session.ts` | The token in `sessionStorage`, `useSession()`, why the last session ended |
| `apps/web/ui/src/api.ts` | The token in each request; a 401 ends the session; a 429 says "Slow down" |
| `apps/web/ui/src/components/LoginPage.tsx` | The login form: log in or make a user |
| `apps/web/ui/src/App.tsx`, `components/Sidebar.tsx` | The login gate; the user name and Log out |
| `compose.yaml`, `.env.example` | `JWT_SECRET` is required (`:?`), `WEB_REGISTER`, `WEB_CORS_ORIGINS` |
| `apps/web/api/tests/test_auth.py` | 9 tests: login, tokens, 401, 403, 409, the hash, two users, every route |
| `apps/web/api/tests/test_limits.py` | 7 tests: the bucket, 429 for turns and logins, 422, 413, 411, CORS |
| `apps/web/ui/src/session.test.ts`, `components/LoginPage.test.tsx` | 9 Vitest tests of the login state and the form |

Each file has a `<file>.md` explainer beside it. The tests that are not about the login replace
`current_user` with a fixed user (`app.dependency_overrides`). The owner check still runs.

## Run it

Make a secret, then start the API and the page:

```bash
echo "JWT_SECRET=$(python -c 'import secrets; print(secrets.token_urlsafe(48))')" >> .env
uv run agent-web --port 8000
cd apps/web/ui && npm run dev        # http://localhost:5173: the login page
```

With curl:

```bash
curl -s -X POST http://127.0.0.1:8000/auth/register -H 'content-type: application/json' \
  -d '{"name": "ada", "password": "correct horse battery"}'
TOKEN=$(curl -s -X POST http://127.0.0.1:8000/auth/login -H 'content-type: application/json' \
  -d '{"name": "ada", "password": "correct horse battery"}' | python -c "import json,sys; print(json.load(sys.stdin)['access_token'])")
curl -s http://127.0.0.1:8000/threads -H "authorization: Bearer $TOKEN"
```

In containers, put `JWT_SECRET` in `.env` beside `POSTGRES_PASSWORD`, then
`docker compose up --build --wait`.

### The checks that ran, 2026-12-19

Windows 11. No model was called: the browser check used the real API with a scripted model.

| Check | Result |
|---|---|
| `uv run pytest apps/web` | 45 passed, 1 skipped (Postgres) |
| `test_postgres.py` against `postgres:17.12-alpine` in Docker | 1 passed, two runs in a row |
| `web_users` rows in that Postgres | `$argon2id$v=19$m=65536,t=3,p=4...`, no password text |
| One Argon2id hash, one verify (`PasswordHash.recommended()`) | about 25 ms each |
| `uv run agent-web` with no `JWT_SECRET` | stops: `ValueError: Set JWT_SECRET to 32 bytes or more.` |
| `docker compose config` with no `JWT_SECRET` | exit 1: `required variable JWT_SECRET is missing a value: set JWT_SECRET in .env` |
| `GET /api/threads` through the Vite proxy, no token | 401 `{"detail":"Log in first."}`, `www-authenticate: Bearer` |
| Chromium: wrong password | the alert says `401: Wrong name or password.` |
| Chromium: make a user, log in, send 6 messages fast | the 6th shows `Slow down. Try again in 3 s.` |
| Chromium: a bad token in `sessionStorage`, then reload | back to the login page, with the status `Log in first.` |
| Chromium: Log out | the login page; `sessionStorage.length` is 0; the first Tab goes to Name |
| Mutation: no owner check on `GET /pending` | 2 tests fail (`At index 1 diff: 200 != 404`) |
| Mutation: no `endSession` on a 401 in `api.ts` | 1 Vitest test fails |

### The live run, 2026-12-21

The lesson 38 containers, Chromium through nginx on http://127.0.0.1:8638, real Ollama on the host.
Each user made an account on the page, in a new browser context.

| Check | Result |
|---|---|
| ada, `llama3.1:8b`: "What is 6*7? Answer with the number only." | "42". Her list: 1 chat, her own |
| bob, `qwen38-27b`: "What is the capital of France? Answer in one word." | "Paris". His list: 1 chat, his own |
| `GET /api/threads/<ada's chat>/messages` with ada's token | 200 |
| The same with bob's token; bob's chat with ada's token | 404, 404 |
| `docker compose down`, then `up --wait` (22 s), log in again | each user still sees the one chat, the same title; the same 200, 404, 404 |
| Page errors | none |

## What can go wrong

| Symptom (as seen) | Cause | Fix |
|---|---|---|
| `ValueError: Set JWT_SECRET to 32 bytes or more. Make one: python -c "import secrets; print(secrets.token_urlsafe(48))"` | No secret, or a short one | Put a long random value in `.env` |
| `required variable JWT_SECRET is missing a value: set JWT_SECRET in .env` | Compose with no secret in `.env` | The same fix |
| `assert 11 >= 12` in the route test | FastAPI 0.168 keeps an included router as one `_IncludedRouter` entry in `app.routes` | Walk `auth_router.routes` too |
| Every line of `app.py` changed in `git diff` | Python's `write_text` on Windows wrote CRLF | Write with `newline="\n"`; `.gitattributes` forces LF on commit |
| `404 No such thread.` for an old chat after a restart | No `DATABASE_URL`: the owners were in memory | Use Postgres for history you want to keep |
| `429` after five quick messages | `TURN_BURST = 5`, then one each 6 s | Wait, or change the numbers in `config.py` |

Known limits, filed for later lessons:

- The browser tools (lesson 36) used one page for the whole server: two users shared it and its
  live view. Fixed in issue #49: each user has their own browser, stopped after
  `WEB_BROWSER_IDLE_S` with no turn. Two threads of one user still share one page.
- All users read the same `WEB_FILES_ROOT`. Writes still need a yes, but reads do not. Fixed in
  issue #50: each user's file tools see only `WEB_FILES_ROOT/<user ID>`.
- The bucket is for each process. Run one uvicorn worker, or move the buckets to Redis.
- No TLS: a password goes as plain text from the browser to nginx. Put a TLS proxy in front
  before you open the port to a network.

## Exercises

1. Add a refresh token: a long-lived `HttpOnly` cookie on `/auth/refresh` that gives a new access
   token. Check: after 15 minutes the page stays logged in, and `document.cookie` does not show it.
2. Add `limit_req` for `/api/auth/` in `docker/nginx.conf`. Check: 20 fast logins with random
   names get 503 from nginx, before the API hashes anything.
3. Give each user their own Browser in `live.py`. Check: a test where two users open two pages,
   and each live view shows only its own URL.
