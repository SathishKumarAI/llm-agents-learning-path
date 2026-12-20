/* The chat as data: the API's events and saved messages become a list of items to show.
 * Owns: the event and item types, applyEvent() (the reducer) and fromHistory().
 * Does not own: the network (api.ts), React state (useChat.ts) or how an item looks (components). */

export type Args = Record<string, unknown>;
export type ApprovalRequest = { name: string; args: Args; description?: string };

// The six events of apps/web/api/agent_web/sse.py. `type` is in each event's data.
export type ApiEvent =
  | { type: "text"; text: string }
  | { type: "tool_call"; id: string; name: string; args: Args }
  | { type: "tool_result"; id: string; content: string; error: boolean }
  | { type: "approval"; requests: ApprovalRequest[] }
  | { type: "done"; input_tokens: number; output_tokens: number }
  | { type: "error"; message: string };

export type Item =
  | { kind: "user"; text: string }
  | { kind: "assistant"; text: string }
  | { kind: "tool"; id: string; name: string; args: Args; result?: string; error?: boolean }
  | { kind: "approval"; requests: ApprovalRequest[]; answer?: "approve" | "reject" }
  | { kind: "notice"; text: string }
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
    case "done":
      return items;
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
