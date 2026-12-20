/* Tests for sse.ts: the wire format, with the chunks cut where the network can cut them. */
import { describe, expect, it } from "vitest";
import { readEvents, sseParser } from "./sse";

const event = (data: object) => `event: x\r\ndata: ${JSON.stringify(data)}\r\n\r\n`;

function streamOf(...chunks: Uint8Array<ArrayBuffer>[]): ReadableStream<BufferSource> {
  return new ReadableStream({
    start(controller) {
      for (const chunk of chunks) controller.enqueue(chunk);
      controller.close();
    },
  });
}

async function all(body: ReadableStream<BufferSource>): Promise<unknown[]> {
  const got = [];
  for await (const data of readEvents(body)) got.push(data);
  return got;
}

describe("sseParser", () => {
  it("keeps an event that a chunk cuts in two until its blank line comes", () => {
    const parse = sseParser();
    const whole = event({ type: "text", text: "Hi" });
    expect(parse(whole.slice(0, 20))).toEqual([]);
    expect(parse(whole.slice(20))).toEqual(['{"type":"text","text":"Hi"}']);
  });

  it("reads LF and CRLF line ends, and skips comment and id lines", () => {
    const parse = sseParser();
    const text = ': ping\n\nid: 1\ndata: {"a":1}\n\n' + event({ b: 2 });
    expect(parse(text)).toEqual(['{"a":1}', '{"b":2}']);
  });

  it("joins the data lines of one event with a new line", () => {
    expect(sseParser()("data: one\ndata: two\n\n")).toEqual(["one\ntwo"]);
  });
});

describe("readEvents", () => {
  it("keeps a UTF-8 character whole when the bytes are cut inside it", async () => {
    const text = "3 × 12 = 36 ✓";
    const bytes = new TextEncoder().encode(event({ type: "text", text }));
    const cut = bytes.indexOf(0xc3) + 1; // inside the two bytes of the times sign
    const got = await all(streamOf(bytes.slice(0, cut), bytes.slice(cut)));
    expect(got).toEqual([{ type: "text", text }]);
  });

  it("gives the last event even when the stream ends with no blank line", async () => {
    const got = await all(streamOf(new TextEncoder().encode('data: {"type":"done"}')));
    expect(got).toEqual([{ type: "done" }]);
  });
});
