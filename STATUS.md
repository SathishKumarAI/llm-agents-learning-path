# STATUS

Date: 2026-12-19.

## Where I stopped

Step 00 (scaffold, PR #1) and lesson 01 (first model call, PR #2) are merged. Lesson 02 (messages and prompts, PR #4) is merged.
The tech stack is in `docs/STACK.md`. All lessons, 00 to 40, are merged. The web API needs `JWT_SECRET` (32 bytes or more) in `.env` (no release tag is pushed yet: see `docs/RELEASE.md`). Lesson 38: put `POSTGRES_PASSWORD` in `.env`, then `docker compose up --build --wait`, and open http://127.0.0.1:8638 (port 8080 is taken on this machine) (Parts 1 to 6 done; Part 7, the CLI, and Part 8, the web, started). Lesson 34 (the web API) needs Postgres for saved chats: Docker `postgres:17-alpine`, `DATABASE_URL` (empty = in memory). Lesson 35 (the React page in `apps/web/ui`) needs Node 24 and npm: run `uv run agent-web`, then `npm run dev` in `apps/web/ui`. Lesson 22 needs `uv run playwright install chromium`. Lesson 17 needs `npx` (Node). Lesson 12 needs `ollama pull nomic-embed-text`. From lesson 08 on, use `ollama:qwen38-27b` for live runs:
`llama3.1:8b` fails multi-step tasks and reports false success.
The plan now has
a browser agent part (steps 21 to 26), 41 steps in total.

## Next action

Run the live batch: every lesson README that says "not run yet" (33, 37, 38, 39, 40, and the
live view card of 36). Then cut release 0.1.0 if the person says so (`docs/RELEASE.md`) (agents in parallel worktrees), then build 37 and 39; then the live batch (see the lesson READMEs that say "not run yet") with `docs/prompts/build-lesson.md`.

## Environment

| Item | Value |
|---|---|
| Python | 3.12.10 |
| uv | 0.11.32 |
| Ollama | 0.40.22, has `llama3.1:8b` (default, 5/6 on tool tasks), `qwen38-27b` (6/6, slower), `gpt-oss:20b`, `qwen2.5-coder:14b` (writes tool calls as text) |
| API keys | none set |

## Open

- The user said yes to remove the old empty folder `shelf/product/agent_creation_llms/`. Windows
  refused while the Claude Code session ran in it ("Device or resource busy"). Remove it after
  the session closes.
