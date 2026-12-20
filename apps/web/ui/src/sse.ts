/* Server-sent events from a fetch body. EventSource sends only GET, and a turn is a POST.
 * Owns: the SSE wire format (a blank line ends an event, `data:` lines, `:` comments).
 * Does not own: what an event means (chat.ts) or the request itself (api.ts). */

/** A parser with memory. Give it each text chunk; it gives the data of each finished event.
 * A chunk can end in the middle of an event, so the rest waits for the next chunk. */
export function sseParser(): (chunk: string) => string[] {
  let buffer = "";
  return (chunk) => {
    buffer += chunk;
    const blocks = buffer.split(/\r\n\r\n|\n\n|\r\r/); // the spec allows all three line ends
    buffer = blocks.pop() ?? "";
    const out: string[] = [];
    for (const block of blocks) {
      const data = block
        .split(/\r\n|\n|\r/)
        .filter((line) => line.startsWith("data:"))
        .map((line) => line.slice(5).replace(/^ /, ""));
      if (data.length > 0) out.push(data.join("\n")); // a comment-only block has no data
    }
    return out;
  };
}

/** Each event's data JSON, in order, until the stream ends. Aborting the fetch ends it with
 * an AbortError, which the caller catches. */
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
