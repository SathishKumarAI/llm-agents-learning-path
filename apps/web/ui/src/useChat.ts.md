# `apps/web/ui/src/useChat.ts`

## What this file does
`useChat()` is the React hook with all the app's state. That is the threads, the open thread, its
items, the busy flag and the models. It does every call to `api.ts`:
send, Stop, Retry, Approve or Reject, open, delete. It has no markup.

## Why it exists
The components only show state and call functions. All behaviour is in one file. A change to
"what Stop does" opens this file only.

## How to think about it
One stream at a time. `run()` starts it, reads each event into `applyEvent`, and ends it. Each
action is a small function around `run()`.

| Action | What it does |
|---|---|
| `send(text)` | makes a thread at the first message, adds the user item, streams the turn |
| `stop()` | aborts the `fetch`. The stream ends with "Stopped." |
| `retry()` | drops the items after the last question, then sends it again |
| `answer("approve" \| "reject")` | marks the card, then streams `/resume` |
| `open(id)` | stops the old stream, loads the saved thread |
| `remove(id)` | deletes the thread, and closes it if it is open |

## Block by block

### Block 1: one stream, and only its own

```ts
      const abort = new AbortController();
      controller.current = abort;
      setBusy(true);
      const mine = () => controller.current === abort; // false after open() took over
```

- **What:** each stream has its own `AbortController`. `controller` holds the current one.
- **Why `mine()`:** `open()` aborts the old stream. The abort arrives later, as an exception. Without
  this check, the old stream wrote "Stopped." into the newly opened thread.
- **How to think:** an async callback can run after the state it was made for is gone. Check
  that it still owns the state before it writes.

### Block 2: Stop is a notice, not an error

```ts
      } catch (error) {
        const text = abort.signal.aborted ? "Stopped." : (error as Error).message;
        if (mine()) setItems((now) => [...now, { kind: abort.signal.aborted ? "notice" : "error", text }]);
```

- **What:** an abort gives a grey "Stopped.". Any other failure (a 409, a 502, a cut connection)
  gives a red error item with the message.
- **Why `setItems((now) => ...)`:** events arrive faster than React renders. The function form
  always adds to the newest list.

### Block 3: Retry

```ts
  const retry = useCallback(() => {
    const last = lastQuestion(items);
    if (last) void send(last.text, last.before);
  }, [items, send]);
```

- **What:** the screen shows the question one time, and the new answer.
- **Limit:** the server's thread keeps the first copy of the question too. A reload shows the
  question two times. The API has no route to remove the last turn.

### Block 4: Approve or Reject

```ts
      const decisions = card.requests.map(() => ({ type: decision })); // one for each paused call
      void run((signal) => api.resume(threadId, decisions, model, signal));
```

- **What:** one card answers all paused calls of the turn, with one decision each.
- **Why:** the API refuses the wrong number of decisions with a 422.
- **Measured (2026-12-19):** after Approve, `answer.txt` had "36". After Reject, `reject.txt` did
  not exist. The model said "You rejected that write. What would you like me to do instead?".

### Block 5: open a thread

```ts
    const old = controller.current;
    controller.current = null; // the old thread's stream must not write into the new one
    old?.abort();
    setBusy(false);
```

- **What:** first stop the old stream, then load the new thread. Lesson 36 loads three things
  at once: the messages, `GET /pending` and `GET /files`. `withPending` adds the approval card.
- **Why `setBusy(false)` here:** `run()` resets busy only if it still owns the stream. After
  `controller.current = null`, it does not.

### Block 6: attach a file (lesson 36)

```ts
      const thread = await ensureThread();
      if (thread === null) return;
      setUploading(true);
```

- **What:** a new chat gets its thread ID at its first file, as at its first message
  (`ensureThread`). The new row goes into `files`. A refusal shows in the banner.

### Block 7: the thread in the URL (lesson 36)

```ts
  useEffect(() => {
    const id = decodeURIComponent(window.location.hash.slice(1));
    if (id) void open(id);
  }, [open]);
```

- **What:** the open thread is in the URL as `#<id>`. A reload opens it again, with its approval
  card.
- **Why:** without it, a reload showed an empty chat. The person had to find the thread in the
  sidebar to answer the approval.
- **Measured (2026-12-19):** after a reload, the approval card was back in 0.04 s and 0.05 s (two
  runs). The input said "Approve or reject the call first.".

## What can go wrong

| Symptom | Cause | Fix |
|---|---|---|
| "Stopped." in a thread that you just opened | The old stream wrote after the switch | The `mine()` check |
| `409: This thread waits for an approval. POST to its /resume first.` | Fixed in lesson 36: open() reads `/pending` | If it comes back, check that `getPending` runs in open() |
| `415: photo.png is not one of: .md, .markdown, .txt.` in the banner | The person attached another file type | Expected: attach() shows the API's reason |
| `502: Bad Gateway. Is the API running? Start it: uv run agent-web` | The dev proxy finds no API | Start the API on the port that `AGENT_API` names |
| A question two times after a reload | Retry sends it again. The server keeps both | Expected. See Block 3 |

## Try it
1. Remove `if (mine())` before the notice. Send a long question, then open another thread.
   Check: "Stopped." shows in the new thread. Put it back.
