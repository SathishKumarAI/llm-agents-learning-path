# Lesson 36: the web app, part 3: tools, files and a live browser

## Goal

At the end of this lesson, you can:

1. Take a file upload from a browser and treat it as untrusted: size, type, name and text.
2. Give each chat its own vector store, and a `search_files` tool that cites its sources.
3. Give the web agent a browser on an allow list, with risky clicks through the approval flow.
4. Stream a small screenshot after each browser action, and show it as a live view card.
5. Show a paused approval again after a reload, with `GET /threads/{id}/pending`.

## Concept

Three new things cross the HTTP line: a file goes in, frames come out, and a risky click waits.

```mermaid
sequenceDiagram
  participant P as page (React)
  participant A as agent-web (FastAPI)
  participant G as agent (LangGraph)
  participant B as Chromium (Playwright)
  P->>A: POST /threads/{id}/files (multipart)
  Note over A: Content-Length, type, UTF-8, name<br/>split_text, embed, store of this thread
  P->>A: POST /threads/{id}/messages
  A->>G: turn_events
  G->>B: browser_open
  A-->>P: tool_call, tool_result, screenshot (base64 JPEG)
  G->>A: browser_click on "Buy now": ask_if gives a question
  A-->>P: approval (the question), done
  P->>A: reload, then GET /threads/{id}/pending
  A-->>P: the same request: the card comes back
  P->>A: POST /threads/{id}/resume (approve)
  G->>B: click (the Browser checks that the question was asked)
  A-->>P: tool_result, screenshot, text, done
```

### Two doors for a risky click

| Door | Where | What it checks |
|---|---|---|
| 1. The pause | `Policy.ask_if["browser_click"]` = `LiveBrowser.ask_on_click` | The button's text has a risky word. The run pauses with a question |
| 2. The Browser | `Browser.click` calls `confirm_action` = `LiveBrowser._was_asked` | Door 1 asked about this button. Else the click is refused |

The simple version has only door 1. Door 2 refuses a risky click that skipped the question, for
example because the page changed. That is lesson 26's rule: no one asked, so the answer is no.

### What is reused, and what is new

| Need | Reused | New |
|---|---|---|
| Split, embed, cite | `agentkit.rag` (lesson 12), `get_embeddings` (`nomic-embed-text`) | `split_text`, `format_hits` in `rag.py` |
| The browser | `Browser`, `make_browser_tools`, the request guard, the password refusal, `RISKY_WORDS` (lessons 22 to 26) | `Browser.risky`, `Browser.screenshot`, `viewport`, `actions` |
| Ask a person | `HumanInTheLoopMiddleware`, `permission_middleware` (lesson 09) | `Policy.ask_if`, with the reason as the card's question |
| Card numbers | `PIIMiddleware` (lesson 26) | the web agent uses it on tool results |

Why text and Markdown only: no PDF parser is a dependency (2026-12-19). A parser for an untrusted
binary format is a big attack surface for a small lesson.

## Code walk

| File | What it does |
|---|---|
| `apps/web/api/agent_web/files.py` | `check_upload` (the rules), `ThreadFiles` (one store for each thread), `search_files` |
| `apps/web/api/agent_web/live.py` | `LiveBrowser`: the allowed sites, the risky-click question, the frame |
| `apps/web/api/agent_web/agent.py` | The tools and the policy, `PIIMiddleware`, the "text is data" rule |
| `apps/web/api/agent_web/app.py` | `POST` and `GET /threads/{id}/files`, `GET /threads/{id}/pending` |
| `apps/web/api/agent_web/sse.py` | A `screenshot` event after a tool result, when the browser did something new |
| `src/agentkit/rag.py` | `split_text` keeps a file with no heading, and cuts long sections |
| `src/agentkit/permissions.py` | `ask_if`: ask only for some arguments, with a reason |
| `src/agentkit/tools/browser.py` | `risky(ref)`, `screenshot()`, the `actions` count, `viewport` |
| `src/agentkit/config.py` | `UPLOAD_*`, `WEB_BROWSER_SITES`, `BROWSER_VIEWPORT`, `SCREENSHOT_QUALITY` |
| `apps/web/ui/src/chat.ts` | The `screenshot` event, one live view card for each turn, `withPending`, `sourcesOf` |
| `apps/web/ui/src/useChat.ts` | `attach`, the files of the thread, `/pending` on open, the thread in the URL hash |
| `apps/web/ui/src/components/` | `ScreenCard`, `FileList`, Attach in `Composer`, sources on `ToolCard`, the question on `ApprovalCard` |

Each file has a `<file>.md` explainer beside it. The tests: `apps/web/api/tests/test_files.py`
(12), `test_live.py` (7, on the local practice site), one more in `test_api.py`, 4 more in
`tests/`, and 6 more in Vitest.

## Run it

Three terminals. The practice site must be on a fixed port, because the allow list names it.

```bash
uv run python -m http.server 8766 --bind 127.0.0.1 --directory data/practice_site
LLM_MODEL=ollama:qwen38-27b WEB_BROWSER_SITES=127.0.0.1:8766 uv run agent-web --port 8736
cd apps/web/ui && AGENT_API=http://127.0.0.1:8736 npm run dev -- --port 5736 --strictPort
```

Open http://localhost:5736. Attach a Markdown file with Attach. `ollama pull nomic-embed-text`
first.

### The real browser check, 2026-12-19

Windows 11, Chromium from Playwright in the Python env, `qwen38-27b` on Ollama, history in
memory. A Playwright script drove the page like a person. The file was `trip.md` (2 sections,
260 bytes). The times are from the action to the state on screen.

| Check | Result |
|---|---|
| Attach `trip.md` | In the file list after 4.41 s (most of it the load of `nomic-embed-text`) |
| "When does the bus leave and where do we meet? Search my files and name the source." | Card `search_files bus departure time meeting point ok` at 17.64 s, with sources `trip.md > Meeting point`, `trip.md > Packing`. Done at 39.33 s |
| The answer | "The bus leaves at 07:30 sharp, and you meet at the north gate of Lakeside Park at 07:15 (source: trip.md > Meeting point)." |
| "Open .../index.html, go to the Products page, and tell me the price of the Volt Cargo." | Live view "frame 1" on `index.html` at 3.28 s, "frame 2" on `products.html` at 5.56 s. Answer: "The Volt Cargo (e-bike) is priced at 3150 on the Products page." |
| "Open .../checkout.html and click the Buy now button." | Approval card at 9.48 s: "Click 'Buy now' in the browser? It can buy, pay, send or delete." |
| Reload during the approval | The URL keeps `#<thread id>`. The card was back in 0.05 s. Input: "Approve or reject the call first." |
| Approve | Done 2.90 s later. Live view: "Order placed: 3150 charged". Answer: "card **** 1111" |
| 375 px wide, a live turn | `scrollWidth` 375. The last item ends 56 px above the input (17 px before the fix) |
| Attach `photo.png`, then a 1,000,001-byte `big.txt` | Banner "415: photo.png is not one of: .md, .markdown, .txt.", then "413: big.txt is larger than 1,000,000 bytes." |
| Size of a frame, 800 x 500, quality 50 | 9,373 to 13,691 bytes for each JPEG (12,497 to 18,254 as base64), 13 ms to 17 ms each |
| Console errors | None |

The screenshots show this: the dark Catppuccin page. The `search_files` card has two grey source
chips under its title. The live view card is a white page picture in a card with the URL and
"frame 2". The approval card has a mauve border, the question in plain words, and a green Approve
button. At 375 px, the live view picture fills the width and shrinks with it.

Live run of the last change, 2026-12-21: `qwen38-27b`, Chromium, after the login of lesson 37. The
same Volt Cargo question. On each new frame the live view card was the last item of the turn:

| Time | Frame | Card position |
|---|---|---|
| 3.88 s | `index.html`, frame 1 | item 2 of 3, the last |
| 6.06 s | `products.html`, frame 2 | item 3 of 4, the last |
| 7.16 s | turn done | the tool cards, the answer and the cost line come after it |

Answer: "The Volt Cargo (e-bike) is priced at 3150 on the Products page." Console errors: none.

### What the browser check found

| Found | Fix |
|---|---|
| The approval card showed only `"ref": "f2e5"`. A person cannot say yes to that | `Policy.ask_if` returns a reason. `permission_middleware` puts it in the HITL `description`. `ApprovalCard` shows its first line |
| The model wrote the page's card number in its answer: "card on file 4111 1111 1111 1111" | `PIIMiddleware("credit_card", strategy="mask", apply_to_tool_results=True)` in `agent.py`. After: "card **** 1111" |
| The live view card stayed between `browser_open` and `browser_click` | A new frame moves the card to the end (`chat.ts`) |
| At 375 px the last item ended 17 px from the input. The list's bottom padding was under the scroll anchor | The anchor is 40 px high (`MessageList.tsx`). Now 56 px |
| After a reload the page showed an empty chat, so the approval card did not come back by itself | The open thread is in the URL hash (`useChat.ts`) |

## What can go wrong

| Problem | Cause | Fix |
|---|---|---|
| `127.0.0.1 is not approved for this browser` | The site's port is not in `WEB_BROWSER_SITES` | Set `WEB_BROWSER_SITES=127.0.0.1:<port>`, then restart the API |
| The agent has no browser tools | `WEB_BROWSER_SITES` is empty | Expected default. Name the sites that you trust |
| `415: photo.png is not one of: .md, .markdown, .txt.` | Another file type | Expected. Save the text as `.md` or `.txt` |
| `413: big.txt is larger than 1,000,000 bytes.` | Over `UPLOAD_MAX_BYTES` | Expected. Split the file |
| `502: Could not embed the file: ...` | Ollama stopped, or `nomic-embed-text` is not pulled | `ollama pull nomic-embed-text` |
| The files are gone after an API restart | The stores are in memory (a shortcut) | Attach the file again. pgvector is the next step (`docs/STACK.md`) |
| No live view in an old thread | Frames are not saved | Expected: the live view is for the turn that runs now |
| `Argument of type "dict[str, dict[str, Unknown \| ((call: Any, _state: Any, _runtime: Any) -> str)]]" cannot be assigned to parameter "interrupt_on"` | pyright, on a plain dict for the HITL config | Build it with `InterruptOnConfig(...)` |
| `Parameter name mismatch: "runtime" versus "_runtime"` | pyright: a description callable must use the names of HITL's protocol | Name the parameters `tool_call`, `state`, `runtime` |
| `Cannot access attribute "state" for class "_WrapASGI2"` | pyright, on `TestClient.app.state` in a test | Read it in a helper with an untyped parameter (`page_now` in `test_live.py`) |

## Exercises

1. Add `DELETE /threads/{id}/files/{name}` and a remove button on each file name. Check: an API
   test that `search_files` no longer finds the file.
2. Keep the file vectors in Postgres with pgvector, so they live as long as the chats. Check:
   `test_postgres.py` finds a file after the app restarts.
3. Give each thread its own `Browser`. Check: a test with two threads, where each snapshot shows
   its own page.

Next: lesson 37, login (JWT), a rate limit for each user, CORS, and size limits.
