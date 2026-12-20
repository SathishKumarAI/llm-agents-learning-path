# `apps/web/ui/vite.config.ts`

## What this file does
It sets up Vite 8.4.4: the React and Tailwind plugins, the `/api` proxy of the dev server, and the
test environment of Vitest. It does not own the API paths (`src/config.ts`) or the colours.

## Why it exists
The page and the API run on two ports. Without the proxy, the browser calls another origin, and
the API needs CORS. Without the plugins, JSX and the Tailwind classes do not build.

## How to think about it
In dev, the browser talks only to Vite. Vite sends each `/api/...` request to the API and cuts the
prefix. So the page sees one origin.

```mermaid
flowchart LR
  B[browser] -->|/api/threads| V[Vite :5735]
  V -->|/threads| A[agent-web :8000]
```

We chose the proxy over an API that serves the built files. Then the API stays JSON only, with no
static files and no CORS.

## Block by block

### Block 1: the API's address

```ts
// Where `uv run agent-web` listens. Set AGENT_API for another port.
const api = process.env.AGENT_API ?? "http://127.0.0.1:8000";
```

- **What:** the default is the API's default port, `config.WEB_PORT`.
- **Why an environment variable:** another session can use port 8000. The browser check used
  `AGENT_API=http://127.0.0.1:8735`.
- **How to think:** Node runs this file, not the browser. So `process.env` works here.

### Block 2: the proxy

```ts
proxy: {
  // The page calls /api/threads; the API has /threads. Same origin, so no CORS.
  [API_BASE]: { target: api, rewrite: (path) => path.slice(API_BASE.length) },
},
```

- **What:** `/api/threads/x/messages` goes to `http://127.0.0.1:8000/threads/x/messages`.
- **Why `API_BASE` from `src/config.ts`:** the page and the proxy must use the same prefix. One
  constant in one module keeps them the same.
- **Why the import has `.ts`:** `import { API_BASE } from "./src/config.ts";`. Without the
  extension, Vite 8 warned about `configLoader: 'native'`.
- **SSE:** the proxy streams the response. The measured first tool card came after 1.85 s.

### Block 3: plugins and tests

```ts
plugins: [react(), tailwindcss()],
```

```ts
test: { environment: "node" },
```

- **What:** JSX and fast refresh, the Tailwind classes, and Node as the default test place.
- **Why `node` and not `jsdom`:** the parser and the reducer need no DOM. `cards.test.tsx` asks
  for jsdom in its first line.

## What can go wrong

| Symptom | Cause | Fix |
|---|---|---|
| `http proxy error: /threads` and `Error: connect ECONNREFUSED 127.0.0.1:8735` | The API is not running | Start `uv run agent-web --port 8735` |
| The page shows `502: Bad Gateway. Is the API running? Start it: uv run agent-web` | The same: the proxy answers 502 | The same |
| The text arrives all at once | A proxy in front buffers `text/event-stream` | Turn off buffering in that proxy |
| `(!) Some chunks are larger than 500 kB after minification.` | Shiki in the main chunk: 1,056 kB (325 kB gzip) | Expected. Each language is a lazy chunk |

## Try it
1. Start the API on port 8735, then `AGENT_API=http://127.0.0.1:8735 npx vite --port 5735
   --strictPort`. Open `http://localhost:5735/api/healthz`. Check: `{"status":"ok","history":"memory"}`.
