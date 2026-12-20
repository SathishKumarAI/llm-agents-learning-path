# `apps/web/ui/src/chat.ts`

## What this file does
It turns the API's events and saved messages into a list of items that the page shows. It owns
the event and item types, `applyEvent()` (the reducer), `fromHistory()`, `lastQuestion()` and
`waitsForApproval()`. It has no React, no network and no markup.

## Why it exists
The hard logic of a chat UI is "what is on screen after this event?". Here it is pure functions.
A test gives events and checks items, with no browser and no server.

## How to think about it
A turn is a list of events. The screen is a list of items. The reducer is the function between:
`items = events.reduce(applyEvent, start)`.

| Event | Item change |
|---|---|
| `text` | adds to the last assistant item, or starts one |
| `tool_call` | a new tool card, with no result yet ("running") |
| `tool_result` | puts the result on the card with the same id |
| `approval` | a new approval card |
| `error` | a new error item |
| `done` | nothing |

A saved thread (`GET /threads/{id}/messages`) gives the same items. So one view shows a live
turn and an old thread.

## Block by block

### Block 1: the event types

```ts
export type ApiEvent =
  | { type: "text"; text: string }
  | { type: "tool_call"; id: string; name: string; args: Args }
  | { type: "tool_result"; id: string; content: string; error: boolean }
  | { type: "approval"; requests: ApprovalRequest[] }
  | { type: "done"; input_tokens: number; output_tokens: number }
  | { type: "error"; message: string };
```

- **What:** the six events of `apps/web/api/agent_web/sse.py`, as a TypeScript union.
- **Why a union on `type`:** in `switch (event.type)`, TypeScript knows the fields of each case.
  A missing case is a type error.
- **How to think:** if the API adds an event, add it here first. `tsc` then shows each place to change.

### Block 2: text grows one item

```ts
    case "text": {
      const last = items.at(-1);
      if (last?.kind === "assistant") {
        return [...items.slice(0, -1), { ...last, text: last.text + event.text }];
      }
      return [...items, { kind: "assistant", text: event.text }];
    }
```

- **What:** the API sends one `text` event for each token. They join into one item.
- **Why a new array:** React sees a change only when the reference changes. The reducer never
  changes the old list.
- **Why only the last item:** text after a tool card starts a new item. Then the order on screen
  is the order of the turn.

### Block 3: a result finds its card

```ts
function withResult(items: Item[], id: string, result: string, error: boolean): Item[] {
  const at = items.findIndex((item) => item.kind === "tool" && item.id === id);
  if (at === -1) return [...items, { kind: "tool", id, name: "tool", args: {}, result, error }];
  return items.map((item, i) => (i === at ? { ...item, result, error } : item));
}
```

- **What:** the card with the same call id gets the result.
- **Why the `-1` case:** a result with no card on screen still shows, as a card named "tool". It
  is not lost.

### Block 4: a saved thread

```ts
    if (row.role === "ai") {
      if (row.content) items.push({ kind: "assistant", text: row.content });
      for (const call of row.tool_calls ?? []) items.push({ kind: "tool", ...call });
    }
```

- **What:** an AI message with tool calls becomes one card for each call. The `tool` rows put the
  results on the cards with `withResult`.
- **Why:** the test "gives the same items as the live stream of the same turn" checks this.

### Block 5: Retry and the lock

```ts
export function waitsForApproval(items: Item[]): boolean {
  const last = items.findLast((item) => item.kind === "approval");
  return last?.kind === "approval" && last.answer === undefined;
}
```

- **What:** true while the last approval card has no answer. `Composer.tsx` then locks the input,
  because the API answers a new message with 409.
- **`lastQuestion`:** gives the last user text and the items before it. Retry keeps those items and
  sends the text again.

## What can go wrong

| Symptom | Cause | Fix |
|---|---|---|
| One long text across a tool card | `text` added to an older assistant item | Add only to the last item |
| A tool card stays "running" | The result id is not the call id | Check `tool_call_id` in the saved messages |
| A reloaded paused thread is not locked | `fromHistory` cannot see a pause: the API has no `/pending` route | Lesson 34 exercise 1. Then add an approval item |

## Try it
1. Change `items.at(-1)` to the first assistant item. Run `npm test`. Check: the test "starts a new
   assistant item after a tool card" fails.
