# `apps/web/ui/src/sse.test.ts`

## What this file does
It tests `sse.ts` with no network. It cuts the bytes where a real network can cut them: inside an
event, and inside a UTF-8 character.

## Why it exists
A stream parser can pass every test with whole events and fail on the first real network. These
tests feed the chunks that break a weak parser.

## How to think about it
Ask: where can the bytes be cut? Each answer is one test. `streamOf` makes a `ReadableStream`
from the chunks that you give it, so the test controls each cut.

## Block by block

### Block 1: a stream from chunks

```ts
function streamOf(...chunks: Uint8Array<ArrayBuffer>[]): ReadableStream<BufferSource> {
  return new ReadableStream({
    start(controller) {
      for (const chunk of chunks) controller.enqueue(chunk);
      controller.close();
    },
  });
}
```

- **What:** the same type of body that `fetch` gives, made in memory.
- **Why not mock `fetch`:** `readEvents` takes a stream, not a URL. A stream is the smallest fake.

### Block 2: a cut inside a character

```ts
    const text = "3 × 12 = 36 ✓";
    const bytes = new TextEncoder().encode(event({ type: "text", text }));
    const cut = bytes.indexOf(0xc3) + 1; // inside the two bytes of the times sign
```

- **What:** the first byte of the times sign is `0xc3`. The cut is after it.
- **Why:** the real reply was "36 cookies total (3 boxes × 12)." on 2026-12-19. Model text
  has such characters.

### Block 3: the other cases

- An event cut at byte 20 gives nothing, then the whole event.
- LF and CRLF line ends both work. `: ping` and `id: 1` lines are skipped.
- Two `data:` lines join with a new line.
- A stream with no blank line at the end still gives its last event.

## What can go wrong

| Symptom | Cause | Fix |
|---|---|---|
| `TS2345 ... 'ReadableStream<Uint8Array<ArrayBufferLike>>' is not assignable` | The helper typed its chunks as plain `Uint8Array` | Type them `Uint8Array<ArrayBuffer>`, as here |

## Try it
1. Add a test with `\r` line ends only (`"data: x\r\r"`). Check: `npm test` gives `["x"]`.
