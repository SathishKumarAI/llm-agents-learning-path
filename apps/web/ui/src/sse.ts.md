# `apps/web/ui/src/sse.ts`

## What this file does
It reads server-sent events (SSE) from the body of a `fetch` response. It gives the data JSON of
each event, in order. It does not know what an event means: `chat.ts` owns that.

## Why it exists
A turn is a `POST /threads/{id}/messages` with a JSON body. The browser's `EventSource` sends only
GET, so the page cannot use it. The page reads the stream with `fetch` and a `ReadableStream`.
Then it must cut the bytes into events itself. Without this file, no text streams.

## How to think about it
The simplest version: wait for the whole body, split on blank lines, parse each `data:` line. That
shows nothing until the turn ends. The real version keeps a buffer. Each chunk adds to it. Each
complete event leaves it. The part after the last blank line waits for the next chunk.

| SSE line | What the parser does |
|---|---|
| `event: text` | skips it: the type is also in the data JSON (`apps/web/api/agent_web/sse.py`) |
| `data: {...}` | keeps the text after `data:` and one space |
| `: ping`, `id: 1` | skips it |
| a blank line | ends the event |

## Block by block

### Block 1: the parser with memory

```ts
export function sseParser(): (chunk: string) => string[] {
  let buffer = "";
  return (chunk) => {
    buffer += chunk;
    const blocks = buffer.split(/\r\n\r\n|\n\n|\r\r/); // the spec allows all three line ends
    buffer = blocks.pop() ?? "";
```

- **What:** the last block has no blank line after it yet, so it goes back into the buffer.
- **Why a closure:** the buffer belongs to one stream. Each call to `sseParser()` gets its own.
- **Why three line ends:** the SSE spec allows CRLF, LF and CR. FastAPI sends CRLF.
- **How to think:** a network chunk can end anywhere, even inside a word. Never parse a chunk alone.

### Block 2: the data lines of one event

```ts
      const data = block
        .split(/\r\n|\n|\r/)
        .filter((line) => line.startsWith("data:"))
        .map((line) => line.slice(5).replace(/^ /, ""));
      if (data.length > 0) out.push(data.join("\n")); // a comment-only block has no data
```

- **What:** an event can have more than one `data:` line. The spec joins them with a new line.
- **Why remove only one space:** the spec removes one space after the colon. Data can start with a space.

### Block 3: bytes to events

```ts
export async function* readEvents(body: ReadableStream<BufferSource>): AsyncGenerator<unknown> {
  const parse = sseParser();
  // TextDecoderStream keeps a UTF-8 character whole when the network cuts it in two.
  const reader = body.pipeThrough(new TextDecoderStream()).getReader();
  try {
    for (;;) {
      const { value, done } = await reader.read();
      for (const data of parse(done ? "\n\n" : value)) yield JSON.parse(data);
      if (done) return;
    }
  } finally {
    reader.releaseLock();
  }
}
```

- **What:** an async generator. The caller writes `for await (const event of readEvents(body))`.
- **Why `TextDecoderStream`:** `"×"` is two bytes in UTF-8. A chunk can end between them.
  A plain `TextDecoder().decode(chunk)` for each chunk gives two broken characters.
- **Why `"\n\n"` at the end:** a stream that stops with no blank line still gives its last event.
- **Why `BufferSource`:** TypeScript 7 refuses `ReadableStream<Uint8Array>` into
  `TextDecoderStream`. Its writable side takes `BufferSource`.
- **How to think:** Stop aborts the `fetch`. Then `reader.read()` throws an `AbortError`. The
  caller (`useChat.ts`) catches it. This file does not.

## What can go wrong

| Symptom | Cause | Fix |
|---|---|---|
| The text comes all at once at the end | A proxy buffers `text/event-stream` | Turn off buffering in the proxy. Vite's dev proxy streams |
| `SyntaxError: Unexpected token` from `JSON.parse` | A chunk was parsed before its blank line came | Keep the buffer. Test: `sse.test.ts` cuts an event in two |
| A broken character in the text | Bytes decoded one chunk at a time | Use `TextDecoderStream` |

## Try it
1. Remove `buffer = blocks.pop() ?? "";` and keep the last block. Run `npm test`. Check: the test
   "keeps an event that a chunk cuts in two" fails.
2. Replace `pipeThrough(new TextDecoderStream())` with a decode of each chunk. Check: the UTF-8 test fails.
