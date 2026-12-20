# `apps/web/ui/src/api.ts`

## What this file does
It has one function for each route of the web API that the UI uses. An HTTP error becomes an
`Error` with the API's own text. It does not own the paths (`config.ts`), the SSE format
(`sse.ts`) or the chat state (`useChat.ts`).

## Why it exists
The components and the hook must not know URLs, headers or status codes. This file is the one
place that does.

## How to think about it
Two kinds of call. A plain call gives JSON. A turn gives a stream of events. Both go through
`call()`, so each error has the same form: `"<status>: <detail>"`.

| Function | Route |
|---|---|
| `listModels` | `GET /models` |
| `listThreads`, `newThread` | `GET /threads`, `POST /threads` |
| `getMessages`, `deleteThread` | `GET /threads/{id}/messages`, `DELETE /threads/{id}` |
| `sendMessage` | `POST /threads/{id}/messages` (SSE) |
| `resume` | `POST /threads/{id}/resume` (SSE) |

AG-UI is not used. The API of lesson 34 sends the repo's own six events: `text`, `tool_call`,
`tool_result`, `approval`, `done`, `error`.

## Block by block

### Block 1: one error form

```ts
const body = await response.json().catch(() => ({}));
const detail = typeof body.detail === "string" ? body.detail : JSON.stringify(body.detail);
// 502 comes from the dev proxy (vite.config.ts) when nothing listens on the API's port.
const hint = response.status === 502 ? ". Is the API running? Start it: uv run agent-web" : "";
throw new Error(`${response.status}: ${detail ?? response.statusText}${hint}`);
```

- **What:** FastAPI's `{"detail": ...}` becomes the error text. A 422 has a list as detail, so
  it becomes JSON text.
- **Why the API's text:** it tells the person what to do. The browser showed `409: This thread
  waits for an approval. POST to its /resume first.`
- **Why the 502 hint:** with the API stopped, the first browser check showed only `502: Bad
  Gateway`. That does not say what to do.
- **How to think:** an error that the person sees must name the next action.

### Block 2: a turn as a stream

```ts
async function* stream(url: string, body: unknown, signal: AbortSignal) {
  const response = await call(url, { ...json(body), signal });
  if (!response.body) throw new Error("The response has no body to stream.");
  yield* readEvents(response.body) as AsyncGenerator<ApiEvent>;
}
```

- **What:** POST the body, check the status, then give each event as it arrives.
- **Why `fetch` and not `EventSource`:** `EventSource` sends only GET, with no body. A turn is a
  POST with the question in it.
- **Why `signal`:** Stop calls `abort()`. The fetch and the read end at once.
- **Why the cast:** `readEvents` gives `unknown` data. The API is the contract for its shape.

### Block 3: the model in each turn

```ts
export const sendMessage = (id: string, text: string, model: string, signal: AbortSignal) =>
  stream(paths.messages(id), { text, model }, signal);
```

- **What:** each message and each resume sends the name from the model picker.
- **Why also on resume:** after the tool runs, the model answers again. It must be the same one.
  The browser check saw `"model": "ollama:qwen38-27b"` in each POST body.

### Block 4: files and the pending approval (lesson 36)

```ts
export const uploadFile = async (id: string, file: File): Promise<ThreadFile> => {
  const form = new FormData();
  form.append("file", file);
  return (await call(paths.files(id), { method: "POST", body: form })).json();
};
```

- **What:** the browser writes the multipart body, its boundary and its `Content-Length`. No
  `content-type` header is set here: a hand-made one would have no boundary.
- **`getPending`:** gives the `requests` of `GET /threads/{id}/pending`.

## What can go wrong

| Symptom | Cause | Fix |
|---|---|---|
| `502: Bad Gateway. Is the API running? Start it: uv run agent-web` | Nothing listens on the API port | Start the API |
| `409: This thread waits for an approval. POST to its /resume first.` | A message to a paused thread, after a reload | Lesson 34 exercise 1: add `GET /threads/{id}/pending` |
| `422: [...]` with a JSON list | The body does not match the API's model | Check the field names against `app.py` |

## Try it
1. Stop the API, keep Vite running, and open the page. Check: the red banner shows the 502 text
   with the hint.
