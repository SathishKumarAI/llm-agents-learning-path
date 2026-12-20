# `apps/web/ui/src/config.ts`

## What this file does
It holds each constant of the UI that is not a colour: the API prefix, the API paths and the code
colour theme. Colours are in `theme.css`.

## Why it exists
The paths must match the routes of `apps/web/api/agent_web/app.py`. If each file wrote its own
string, one route change would mean a hunt through the code.

## How to think about it
This file is the UI's `agentkit/config.py`. A leaf file never writes a path or a theme name. It
imports the name from here.

## Block by block

### Block 1: the prefix

```ts
// The dev server sends this prefix to the API and cuts it (vite.config.ts).
export const API_BASE = "/api";
```

- **What:** each request of the page starts with `/api`.
- **Why one constant:** `vite.config.ts` imports it for the proxy. The page and the proxy cannot
  use two different prefixes.

### Block 2: the paths

```ts
export const paths = {
  login: `${API_BASE}/auth/login`,
  register: `${API_BASE}/auth/register`,
  models: `${API_BASE}/models`,
  threads: `${API_BASE}/threads`,
  thread: (id: string) => `${API_BASE}/threads/${encodeURIComponent(id)}`,
  messages: (id: string) => `${API_BASE}/threads/${encodeURIComponent(id)}/messages`,
  resume: (id: string) => `${API_BASE}/threads/${encodeURIComponent(id)}/resume`,
  pending: (id: string) => `${API_BASE}/threads/${encodeURIComponent(id)}/pending`,
  files: (id: string) => `${API_BASE}/threads/${encodeURIComponent(id)}/files`,
};
```

- **What:** one entry for each route that `api.ts` calls.
- **Why `encodeURIComponent`:** a thread ID comes from the server, but a `/` or `?` in it would
  change the route. The encode keeps the ID as one path part.
- **How to think:** a function for a path with an ID, a string for a fixed path.

### Block 2b: the file picker (lesson 36)

```ts
export const UPLOAD_ACCEPT = ".md,.markdown,.txt,text/markdown,text/plain";
```

- **What:** the file picker shows only text and Markdown files.
- **Why the API checks again:** `accept` is a hint to the browser. A script can send any file. The
  real rule is `UPLOAD_SUFFIXES` in `src/agentkit/config.py`. Change both together.

### Block 3: the code colour

```ts
// Shiki's name for the code colour theme. Light and dark are the same: the page is always dark.
export const CODE_THEME = "catppuccin-mocha";
```

- **What:** Shiki's own Catppuccin Mocha theme. `MessageList.tsx` gives it for light and dark.
- **Why the same name two times:** streamdown asks for a light and a dark theme. The page has only
  dark. The browser check measured code colours like `rgb(203, 166, 247)`, Mocha's mauve.

### Block 2c: the login (lesson 37)

```ts
export const SESSION_KEY = "agent-web.session";
export const PASSWORD_MIN_CHARS = 12;
```

- **What:** the `sessionStorage` key of the token (`session.ts`), and the API's least password
  length, so the form can say "too short" before a request.
- **Why a copy of a Python number:** the page cannot import `config.py`. The API checks again, so
  a wrong copy only gives a worse message, not a weaker rule.

## What can go wrong

| Symptom | Cause | Fix |
|---|---|---|
| `404 Not Found` on each request | A path here does not match a route in `app.py` | Make them the same |
| Code has no colour | A theme name that Shiki does not have | Use a name from Shiki's bundled themes |

## Try it
1. Change `CODE_THEME` to `"github-dark"`. Open a chat with a code block. Check: the code colours
   change. Change it back.
