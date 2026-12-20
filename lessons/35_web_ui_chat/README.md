# Lesson 35: the web app, part 2: the chat page

## Goal

At the end of this lesson, you can:

1. Read a server-sent event stream from a POST with `fetch` and a `ReadableStream`.
2. Turn the stream into a chat with one pure function, and test it with no network.
3. Show Markdown with code colour while the text streams, and a card for each tool call.
4. Approve or reject a paused call from the page, and stop or retry a turn.
5. Check the page in a real browser, at desktop width and at phone width.

## Concept

The API of lesson 34 sends six events. The page has one reducer, `applyEvent`, that adds each
event to a list of items. React shows the list. A saved thread becomes the same items, so one view
shows a live turn and an old thread.

```mermaid
sequenceDiagram
  participant P as page (React)
  participant V as Vite dev server
  participant A as agent-web (FastAPI)
  P->>V: POST /api/threads/{id}/messages {"text", "model"}
  V->>A: POST /threads/{id}/messages
  A-->>P: event: tool_call, tool_result, text ..., approval, done
  Note over P: sse.ts cuts the bytes into events<br/>chat.ts applyEvent adds each one to the items
  P->>V: POST /api/threads/{id}/resume {"decisions": [{"type": "approve"}]}
  A-->>P: event: tool_result, text ..., done
  Note over P: Stop = AbortController.abort()<br/>Retry = send the last question again
```

Why `fetch` and not `EventSource`: `EventSource` sends only GET. A turn is a POST with a JSON
body. So `sse.ts` reads `response.body` and finds the blank line that ends each event.

### The stack, against `docs/STACK.md`

| `docs/STACK.md` names | This lesson | Why |
|---|---|---|
| React 19, Vite 8, TypeScript, Tailwind CSS 4 | React 19.3.1, Vite 8.4.4, TypeScript 7.1.2, Tailwind 4.3.5 | As named, exact versions pinned |
| shadcn/ui | not added | Plain Tailwind is enough for 5 parts. streamdown uses the shadcn token names, set in `theme.css` |
| TanStack Query | not added | 5 small `fetch` calls. There is no cache to share yet |
| AG-UI | not used | The API sends the repo's own six events (lesson 34). One reducer reads them |
| (a Markdown renderer) | streamdown 2.8.3 and `@streamdown/code` 2.0.1 (Shiki) | react-markdown's last release is 2025-03-07. The rule is a release in the last 6 months |

### The API change: a model picker

The API had one agent with one model. The page needs a picker, so the API now has:

| Change | File |
|---|---|
| `GET /models`: `WEB_MODELS`, with `LLM_MODEL` first | `apps/web/api/agent_web/app.py` |
| `"model"` in the message and resume bodies. A name that is not in the list is a 422 | `app.py` (`_agent_for`) |
| One agent for each model, made at its first use, all on one checkpointer | `app.py` |
| `make_agent(checkpointer, "ollama:...")` takes a name or a model | `agent.py` |
| `WEB_MODELS` setting | `src/agentkit/config.py`, `.env.example` |
| The test of all of it | `apps/web/api/tests/test_api.py` |

The server keeps the list. A browser that can send any model name can make the server load any
model, or call a paid provider.

## Code walk

| File | What it does |
|---|---|
| `apps/web/ui/src/sse.ts` | Bytes to events: `TextDecoderStream`, then split on blank lines, read `data:` lines |
| `apps/web/ui/src/chat.ts` | `applyEvent` (the reducer), `fromHistory`, `lastQuestion`, `waitsForApproval` |
| `apps/web/ui/src/api.ts` | One function for each route. An HTTP error becomes an `Error` with the API's detail |
| `apps/web/ui/src/useChat.ts` | All React state: send, Stop, Retry, Approve, Reject, open, delete |
| `apps/web/ui/src/App.tsx` | The layout: sidebar, conversation, input. A Menu button at phone width |
| `apps/web/ui/src/components/` | `Sidebar`, `MessageList` (Markdown), `ToolCard`, `ApprovalCard`, `Composer` |
| `apps/web/ui/src/theme.css` | Catppuccin Mocha tokens, the focus ring. The only file with colours |
| `apps/web/ui/src/config.ts` | The API paths and the code colour theme |
| `apps/web/ui/vite.config.ts` | The `/api` proxy, the React and Tailwind plugins, Vitest |
| `.github/workflows/ci.yml` | A second job: `npm ci`, typecheck, Vitest, build |

Each file has a `<file>.md` explainer beside it. The tests: `sse.test.ts` (5), `chat.test.ts`
(8), `components/cards.test.tsx` (3, in jsdom), and one more API test.

## Run it

```bash
LLM_MODEL=ollama:qwen38-27b WEB_MODELS=ollama:llama3.1:8b WEB_FILES_ROOT=path/to/folder \
  uv run agent-web --port 8735
cd apps/web/ui && npm ci && AGENT_API=http://127.0.0.1:8735 npm run dev -- --port 5735 --strictPort
```

Open http://localhost:5735. The folder had `notes.txt`: "Bring 3 boxes of 12 cookies."

### The real browser check, 2026-12-19

Windows 11, Chromium from Playwright 1.66.1 in the Python env, `qwen38-27b` on Ollama, history in
memory. A Playwright script drove the page like a person. The times are from the click to the
state on screen.

| Check | Result |
|---|---|
| "Read notes.txt. How many cookies in total? Use the calculator." | Cards `read_file ok`, `calculator ok`. Reply "36 cookies total (3 boxes × 12)." First card at 2.37 s, all done at 4.21 s |
| Open the calculator card | Arguments `{"expression": "3 * 12"}`, result `36` in green |
| "Write the number 36 to answer.txt." | Approval card at 1.84 s. Input says "Approve or reject the call first." No file yet |
| Approve | Done 1.37 s later. `answer.txt` holds `36`. Card says "Approved." |
| "Write the word hello to reject.txt.", then Reject | No file. Card `write_file error`. Reply "You rejected that write. What would you like me to do instead?" |
| A Python function in a code block | Shiki colours: `rgb(203, 166, 247)` (mauve), `rgb(137, 180, 250)` (blue), `rgb(166, 227, 161)` (green) |
| "Count from 1 to 300 ...", then Stop | The text stops. "Stopped." shows. Send comes back |
| Retry | "Stopped." goes. One question on screen, not two. The text streams again |
| Open an old thread from the sidebar | Its cards come back: `read_file ok`, `calculator ok`, `write_file ok` |
| Shift+Enter in the input | The value is `a\nb`. Nothing was sent |
| Tab to a control | Outline `solid`, `2px`, `rgb(203, 166, 247)` |
| Delete a thread (confirm) | The list went from 10 to 9 rows |
| The body of each POST | `"model": "ollama:qwen38-27b"`. The picker offers `ollama:qwen38-27b`, `ollama:llama3.1:8b` |
| 375 px wide: empty page, menu, a thread with all cards open, a code block | `scrollWidth` 375 each time. A code block scrolls inside its box |
| Console errors | None, except the 409 of the next row |
| A paused thread, reload, open it, send "hi" | "409: This thread waits for an approval. POST to its /resume first." |
| The API stopped | Banner "502: Bad Gateway" (then the hint below was added) |

The screenshots show this: a dark Catppuccin page, the thread list on the left, the question in a
grey bubble on the right, cards with a green "ok" or a red "error", and the approval card with a
mauve border and a green Approve button. At 375 px, the sidebar hides behind a Menu button, and
the cards fill the width.

Other measured numbers: `npm test` 16 tests in 1.0 s. `npm run build` in 383 ms. The main chunk
is 1,056 kB (325 kB gzip), most of it Shiki. Each code language is its own chunk, loaded when used.

### What the browser check found

| Found | Fix |
|---|---|
| The message list crashed: "TypeError: destroy is not a function". Chromium's `scrollIntoView` returns a Promise, and the short arrow effect returned it | Braces around the effect body (`MessageList.tsx`) |
| A square focus ring inside the rounded input box | The `:focus-visible` rule moved into `@layer base`, so `focus:outline-none` wins |
| The focus ring of the delete button was cut at the list's edge | `p-1` on the scroll box (`Sidebar.tsx`) |
| "502: Bad Gateway" says nothing about the cause | `api.ts` adds "Is the API running? Start it: uv run agent-web" |
| A code block in an old thread showed plain at 0 ms, coloured at 500 ms | Expected: Shiki loads the language on first use |

## What can go wrong

| Problem | Cause | Fix |
|---|---|---|
| `409: This thread waits for an approval. POST to its /resume first.` | A reload while a call waited. The page does not know that the thread is paused | Lesson 34, exercise 1: `GET /threads/{id}/pending` |
| `502: Bad Gateway. Is the API running? ...` | Nothing listens on the API's port | Start `uv run agent-web`, or set `AGENT_API` to its port |
| `422: Unknown model 'x'. Pick one from GET /models.` | The body names a model that is not in `WEB_MODELS` | Add it to `WEB_MODELS`, then restart the API |
| After Retry and a reload, the question shows two times | Retry sends a new message. The saved thread keeps the first one | Expected for now. A real fix needs a "replace the last turn" route |
| Lines like "1 2 3" on one line | Markdown joins single new lines into one paragraph | Expected Markdown |
| `(!) Some chunks are larger than 500 kB after minification.` | Shiki is big | A warning only. Lazy-load the Markdown view if it matters |
| `npm ci` fails in CI: the lock file is not in sync | A package was added without `npm install` | Run `npm install` in `apps/web/ui`, commit both files |

## Exercises

1. Add `GET /threads/{id}/pending` to the API. On open, show the approval card again. Check: the
   409 row above does not happen.
2. Show the token counts of the `done` event under each reply. Check: a `chat.test.ts` test for
   the new item, and the numbers in the page.
3. Add a Playwright test in `apps/web/ui` with a scripted API (`page.route`), so CI checks Stop and
   Retry with no model. Check: it fails when you remove `abort()` from `stop`.

Next: [lesson 36](../36_web_tools_files/README.md), tool cards with file upload and a live browser view.
