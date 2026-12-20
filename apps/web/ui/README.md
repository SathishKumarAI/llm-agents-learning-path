# `apps/web/ui`: the chat page

A chat page like claude.ai for the agent web API (`../api`). React 19, Vite 8, TypeScript 7,
Tailwind CSS 4, and Catppuccin Mocha colours. Lesson 35 builds it.

## Run it

Two terminals. The API first, then the page:

```bash
uv run agent-web --port 8000                 # from the repo root
cd apps/web/ui && npm ci && npm run dev      # http://localhost:5173
```

Vite sends each request to `/api/...` to the API and cuts `/api` from the path. For another API
port, set `AGENT_API=http://127.0.0.1:8735` before `npm run dev`.

| Command | Does |
|---|---|
| `npm run dev` | the dev server, with the `/api` proxy |
| `npm run typecheck` | `tsc --noEmit` |
| `npm test` | Vitest: the SSE parser, the reducer, the cards, the login state and form |
| `npm run build` | `dist/`, the files that a web server can send |

The model picker shows `GET /models`. Set `WEB_MODELS=ollama:llama3.1:8b,ollama:gpt-oss:20b` in
`.env` to add models. `LLM_MODEL` is always the first one.

## Change -> file

| Change | File |
|---|---|
| A colour, the focus ring, the page background | `src/theme.css` |
| An API path, the code colour theme | `src/config.ts` |
| A request, an HTTP error message, the token in a request | `src/api.ts` |
| Where the login token is kept, log out | `src/session.ts` |
| The login form | `src/components/LoginPage.tsx` |
| How the bytes of a stream become events | `src/sse.ts` |
| How an event or a saved message becomes an item on screen | `src/chat.ts` |
| Send, Stop, Retry, Approve, Attach, open or delete a thread | `src/useChat.ts` |
| The file types that the picker shows | `src/config.ts` (`UPLOAD_ACCEPT`) |
| The page layout, the phone menu | `src/App.tsx` |
| One part of the page | `src/components/` (see its README) |
| The `/api` proxy, the plugins, the test settings | `vite.config.ts` |
| A package version | `package.json`, then `npm install` |

Imports point down: `main.tsx` -> `App.tsx` -> `components/`, `useChat.ts` -> `api.ts` ->
`sse.ts`, `chat.ts`, `config.ts`.

## Why a proxy, and not the API sends the page

The dev server sends `/api` to the API. The other way was to let FastAPI send `dist/`. The proxy
keeps the API as JSON only, and the page and the API have one origin, so there is no CORS. In the
containers (lesson 38), nginx does the same job: `docker/nginx.conf`.
