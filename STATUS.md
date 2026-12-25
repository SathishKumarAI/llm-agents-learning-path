# STATUS

Date: 2026-12-24.

## Where I stopped

- All lessons, 00 to 40, are merged.
- The live batch ran on 2026-12-21 (lessons 33, 36, 37, 38, 39). The results are in each lesson
  README, under "The live run".
- Release `v0.1.0` is out (2026-12-24): GitHub Release, two public GHCR images, signed provenance
  checked. The digests are in `docs/RELEASE.md`.
- Issues #49, #50 and #51 are fixed and closed. No issue is open.

## Next action

None planned. Optional: rerun the #51 load check (20 runs beside one busy loop per core) when the
machine has free memory; the first rerun stopped at 7 of 20.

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

- The session folder `shelf/product/agent_creation_llms/` is a git worktree. Remove it after the
  session closes (Windows refuses while a session runs in it): from
  `now/llm-agents-learning-path`, run `git worktree remove ../../shelf/product/agent_creation_llms`.
- The main checkout `now/llm-agents-learning-path` is at `8ed8089`, behind `origin/main`. Run
  `git pull` there.
