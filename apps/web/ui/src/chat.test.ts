/* Tests for chat.ts: the events and saved messages that become the items on screen. */
import { describe, expect, it } from "vitest";
import {
  type ApiEvent,
  applyEvent,
  fromHistory,
  type Item,
  lastQuestion,
  sourcesOf,
  usageText,
  waitsForApproval,
  withPending,
} from "./chat";

const run = (events: ApiEvent[], start: Item[] = []) => events.reduce(applyEvent, start);
const sum = { expression: "6*7" };

describe("applyEvent", () => {
  it("grows one assistant item from many text tokens", () => {
    const items = run([
      { type: "text", text: "It " },
      { type: "text", text: "is 42." },
      { type: "done", input_tokens: 1, output_tokens: 2 },
    ]);
    expect(items).toEqual([{ kind: "assistant", text: "It is 42." }]);
  });

  it("adds the turn's tokens and cost from a done event that names its model (lesson 39)", () => {
    const done = { type: "done" as const, input_tokens: 1000, output_tokens: 200 };
    const items = run([
      { type: "text", text: "Hi." },
      { ...done, model: "anthropic:claude-sonnet-5-5", cost_usd: 0.004 },
    ]);
    expect(items.at(-1)).toEqual({ kind: "usage", input: 1000, output: 200, cost: 0.004 });
    expect(usageText({ input: 1000, output: 200, cost: 0.004 })).toBe("1,000 tokens in, 200 out, $0.0040");
    expect(usageText({ input: 5, output: 1, cost: null })).toBe("5 tokens in, 1 out, no price for this model");
    expect(usageText({ input: 5, output: 1, cost: 0 })).toBe("5 tokens in, 1 out, $0.0000");
  });

  it("puts a result on its own tool card, found by the call id", () => {
    const items = run([
      { type: "tool_call", id: "c1", name: "read_file", args: { path: "a" } },
      { type: "tool_call", id: "c2", name: "calculator", args: sum },
      { type: "tool_result", id: "c2", content: "42", error: false },
      { type: "tool_result", id: "c1", content: "no such file", error: true },
    ]);
    expect(items).toEqual([
      { kind: "tool", id: "c1", name: "read_file", args: { path: "a" }, result: "no such file", error: true },
      { kind: "tool", id: "c2", name: "calculator", args: sum, result: "42", error: false },
    ]);
  });

  it("starts a new assistant item after a tool card, not one long text across it", () => {
    const items = run([
      { type: "text", text: "Let me look." },
      { type: "tool_call", id: "c1", name: "list_files", args: {} },
      { type: "text", text: "Found it." },
    ]);
    expect(items.map((item) => item.kind)).toEqual(["assistant", "tool", "assistant"]);
  });

  it("does not lose a result whose call is not on screen (a resume after a reload)", () => {
    const items = run([{ type: "tool_result", id: "w1", content: "wrote 2", error: false }]);
    expect(items).toEqual([
      { kind: "tool", id: "w1", name: "tool", args: {}, result: "wrote 2", error: false },
    ]);
  });

  it("shows an approval and an error as their own items", () => {
    const request = { name: "write_file", args: { path: "a.txt" } };
    const items = run([
      { type: "approval", requests: [request] },
      { type: "error", message: "model server is down" },
    ]);
    expect(items).toEqual([
      { kind: "approval", requests: [request] },
      { kind: "error", text: "model server is down" },
    ]);
  });
});

describe("fromHistory", () => {
  it("gives the same items as the live stream of the same turn", () => {
    const saved = fromHistory([
      { role: "human", content: "6*7?" },
      { role: "ai", content: "", tool_calls: [{ id: "c1", name: "calculator", args: sum }] },
      { role: "tool", content: "42", tool_call_id: "c1", error: false },
      { role: "ai", content: "It is 42." },
    ]);
    const live = run(
      [
        { type: "tool_call", id: "c1", name: "calculator", args: sum },
        { type: "tool_result", id: "c1", content: "42", error: false },
        { type: "text", text: "It is 42." },
      ],
      [{ kind: "user", text: "6*7?" }],
    );
    expect(saved).toEqual(live);
  });
});

describe("lastQuestion and waitsForApproval", () => {
  it("finds the last question and keeps only the items before it", () => {
    const items: Item[] = [
      { kind: "user", text: "one" },
      { kind: "assistant", text: "1" },
      { kind: "user", text: "two" },
      { kind: "error", text: "model server is down" },
    ];
    expect(lastQuestion(items)).toEqual({ text: "two", before: items.slice(0, 2) });
    expect(lastQuestion([])).toBeNull();
  });

  it("locks the input only while the last approval has no answer", () => {
    const card: Item = { kind: "approval", requests: [] };
    expect(waitsForApproval([card])).toBe(true);
    expect(waitsForApproval([{ ...card, answer: "reject" }])).toBe(false);
    expect(waitsForApproval([])).toBe(false);
  });
});

describe("the live view and the file search card", () => {
  const shot = (url: string): ApiEvent => ({ type: "screenshot", url, data: "AAAA" });

  it("updates one live view card in each turn, not one card for each frame", () => {
    const items = run([
      { type: "tool_call", id: "o1", name: "browser_open", args: { url: "a" } },
      shot("http://site/a"),
      { type: "tool_call", id: "c1", name: "browser_click", args: { ref: "e5" } },
      shot("http://site/b"),
    ]);
    expect(items.filter((item) => item.kind === "screen")).toEqual([
      { kind: "screen", url: "http://site/b", data: "AAAA", frames: 2 },
    ]);
    expect(items.map((item) => item.kind)).toEqual(["tool", "tool", "screen"]); // under the newest
    const next = run([shot("http://site/c")], [...items, { kind: "user", text: "again" }]);
    expect(next.filter((item) => item.kind === "screen")).toHaveLength(2); // a new turn: a new card
  });

  it("finds each source once in a search_files result", () => {
    const result = "[1] Bring 3.\n(source: notes.md > Packing)\n\n[2] x\n(source: notes.md > Packing)\n\n[3] y\n(source: a.md > start)";
    expect(sourcesOf(result)).toEqual(["notes.md > Packing", "a.md > start"]);
    expect(sourcesOf("No files are attached to this chat.")).toEqual([]);
  });

  it("shows a pending approval again after a reload", () => {
    const request = { name: "browser_click", args: { ref: "e5" } };
    const saved = withPending([{ kind: "user", text: "buy" }], [request]);
    expect(saved.at(-1)).toEqual({ kind: "approval", requests: [request] });
    expect(waitsForApproval(saved)).toBe(true);
    expect(withPending([], [])).toEqual([]);
  });
});
