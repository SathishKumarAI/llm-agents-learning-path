/* The chat as data: the API's events and saved messages become a list of items to show.
 * Owns: the event and item types, applyEvent() (the reducer), fromHistory(), withPending(),
 * sourcesOf() and usageText().
 * Does not own: the network (api.ts), React state (useChat.ts) or how an item looks (components). */

export type Args = Record<string, unknown>;
export type ApprovalRequest = { name: string; args: Args; description?: string };

// The seven events of apps/web/api/agent_web/sse.py. `type` is in each event's data.
export type ApiEvent =
  | { type: "text"; text: string }
  | { type: "tool_call"; id: string; name: string; args: Args }
  | { type: "tool_result"; id: string; content: string; error: boolean }
  | { type: "approval"; requests: ApprovalRequest[] }
  // model and cost_usd since lesson 39. cost_usd is null for a model with no checked price.
  | { type: "done"; input_tokens: number; output_tokens: number; model?: string; cost_usd?: number | null }
  | { type: "error"; message: string }
  | { type: "screenshot"; url: string; data: string }; // data: a base64 JPEG (lesson 36)

export type Item =
  | { kind: "user"; text: string }
  | { kind: "assistant"; text: string }
  | { kind: "tool"; id: string; name: string; args: Args; result?: string; error?: boolean }
  | { kind: "approval"; requests: ApprovalRequest[]; answer?: "approve" | "reject" }
  | { kind: "screen"; url: string; data: string; frames: number } // the live browser view
  | { kind: "notice"; text: string }
  | { kind: "usage"; input: number; output: number; cost: number | null } // one turn (lesson 39)
  | { kind: "error"; text: string };

// One row of GET /threads/{id}/messages (apps/web/api/agent_web/threads.py message_json).
export type SavedMessage = {
  role: "human" | "ai" | "tool" | "system";
  content: string;
  tool_calls?: { id: string; name: string; args: Args }[];
  tool_call_id?: string;
  error?: boolean;
};

function withResult(items: Item[], id: string, result: string, error: boolean): Item[] {
  const at = items.findIndex((item) => item.kind === "tool" && item.id === id);
  if (at === -1) return [...items, { kind: "tool", id, name: "tool", args: {}, result, error }];
  return items.map((item, i) => (i === at ? { ...item, result, error } : item));
}

/** The reducer: the items after one more event. Pure, so a test needs no network. */
export function applyEvent(items: Item[], event: ApiEvent): Item[] {
  switch (event.type) {
    case "text": {
      const last = items.at(-1);
      if (last?.kind === "assistant") {
        return [...items.slice(0, -1), { ...last, text: last.text + event.text }];
      }
      return [...items, { kind: "assistant", text: event.text }];
    }
    case "tool_call":
      return [...items, { kind: "tool", id: event.id, name: event.name, args: event.args }];
    case "tool_result":
      return withResult(items, event.id, event.content, event.error);
    case "approval":
      return [...items, { kind: "approval", requests: event.requests }];
    case "error":
      return [...items, { kind: "error", text: event.message }];
    case "screenshot": {
      // One live view card for each turn. A new frame replaces its picture and moves the card
      // to the end, under the newest action, so the person does not scroll up to see it.
      const turn = items.findLastIndex((item) => item.kind === "user");
      const at = items.findLastIndex((item, i) => item.kind === "screen" && i > turn);
      const card = items[at];
      if (card?.kind !== "screen") {
        return [...items, { kind: "screen", url: event.url, data: event.data, frames: 1 }];
      }
      const next = { ...card, url: event.url, data: event.data, frames: card.frames + 1 };
      return [...items.filter((_, i) => i !== at), next];
    }
    case "done":
      // An API from before lesson 39 sends no model: then there is nothing new to show.
      if (event.model === undefined) return items;
      return [
        ...items,
        { kind: "usage", input: event.input_tokens, output: event.output_tokens, cost: event.cost_usd ?? null },
      ];
  }
}

/** A saved thread as items. The same shapes as a live stream, so one view shows both. */
export function fromHistory(rows: SavedMessage[]): Item[] {
  let items: Item[] = [];
  for (const row of rows) {
    if (row.role === "human") items.push({ kind: "user", text: row.content });
    if (row.role === "ai") {
      if (row.content) items.push({ kind: "assistant", text: row.content });
      for (const call of row.tool_calls ?? []) items.push({ kind: "tool", ...call });
    }
    if (row.role === "tool") {
      items = withResult(items, row.tool_call_id ?? "", row.content, row.error ?? false);
    }
  }
  return items;
}

/** A saved thread that waits for an approval (GET /threads/{id}/pending): its card again,
 * so a reload does not lose the question and the next message is not a 409. */
export function withPending(items: Item[], requests: ApprovalRequest[]): Item[] {
  return requests.length > 0 ? [...items, { kind: "approval", requests }] : items;
}

/** The sources in a search_files result, each once: "(source: notes.md > Packing)". */
export function sourcesOf(result: string): string[] {
  const found = [...result.matchAll(/\(source: (.+?)\)$/gm)].map((match) => match[1]);
  return [...new Set(found)];
}

/** "1,000 tokens in, 200 out, $0.0040". No price is said in words: a cost is never guessed. */
export function usageText(item: { input: number; output: number; cost: number | null }): string {
  const tokens = `${item.input.toLocaleString("en-US")} tokens in, ${item.output.toLocaleString("en-US")} out`;
  return `${tokens}, ${item.cost === null ? "no price for this model" : `$${item.cost.toFixed(4)}`}`;
}

/** The question to send again on Retry, and the items to keep: all before that question. */
export function lastQuestion(items: Item[]): { text: string; before: Item[] } | null {
  for (let i = items.length - 1; i >= 0; i--) {
    const item = items[i];
    if (item.kind === "user") return { text: item.text, before: items.slice(0, i) };
  }
  return null;
}

/** True when the last approval card has no answer yet: the thread waits for Approve or Reject. */
export function waitsForApproval(items: Item[]): boolean {
  const last = items.findLast((item) => item.kind === "approval");
  return last?.kind === "approval" && last.answer === undefined;
}
