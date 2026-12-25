# STATUS

Date: 2026-12-21.

## Where I stopped

- All lessons, 00 to 40, are merged.
- The live batch ran on 2026-12-21 (lessons 33, 36, 37, 38, 39). The results are in each lesson
  README, under "The live run".
- No release tag is pushed. Lesson 40's live release waits for the person's go (`docs/RELEASE.md`).

## Next action

If the person says so, cut release 0.1.0 with `docs/RELEASE.md`. Then check that the GHCR
packages are public.

## How to run the parts

| Part | Needs |
|---|---|
| Lessons 08 and later, live | `ollama:qwen38-27b`. `llama3.1:8b` fails multi-step tasks and reports false success |
| Lesson 12 | `ollama pull nomic-embed-text` |
| Lesson 17 | `npx` (Node) |
| Lessons 22 and later (browser) | `uv run playwright install chromium` |
| Web API (34 and later) | `JWT_SECRET` (32 bytes or more) in `.env`. `DATABASE_URL` empty means history in memory |
| Web page (35 and later) | Node 24: `npm ci`, then `npm run dev` in `apps/web/ui` |
| Containers (38) | `POSTGRES_PASSWORD` and `JWT_SECRET` in `.env`, then `docker compose up --build --wait`, then http://127.0.0.1:8638 (port 8080 is taken on this machine) |

## Environment

| Item | Value |
|---|---|
| Python | 3.12.10 |
| uv | 0.11.32 |
| Ollama | 0.40.22, has `llama3.1:8b` (5/6 on tool tasks), `qwen38-27b` (6/6, slower), `gpt-oss:20b`, `qwen2.5-coder:14b` (writes tool calls as text) |
| Docker | 29.6.2 |
| API keys | none set |

## Open

- The Docker volumes `lessonlive_pgdata`, `lessonlive_workspace` and `lessonlive_ollama` hold the
  live batch's test users, chats and `qwen3:0.6b`. Remove them with
  `docker compose -p lessonlive --profile ollama down -v` when they are not needed.
- The session folder `shelf/product/agent_creation_llms/` is a git worktree (branch
  `session/base`). To remove it: `git worktree remove` from the main repo.
- Fixed: each web user has their own browser (#49) and their own files folder (#50). The lesson
  24 Chrome test now waits up to 120 s for Chrome to exit (#51); the load rerun was stopped at
  7 of 20 runs (all passed) when the machine ran low on memory.
