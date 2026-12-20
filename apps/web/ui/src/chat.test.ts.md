# `apps/web/ui/src/chat.test.ts`

## What this file does
It tests `chat.ts`: the reducer, the saved thread, Retry and the input lock. Each test gives
events or rows and checks the items.

## Why it exists
The items are what the person sees. A wrong reducer shows text in the wrong place, or a tool card
with no result. These tests find that with no browser and no model.

## How to think about it
`run(events)` is `events.reduce(applyEvent, start)`. That is how the page uses the reducer too, one
event at a time. Each test name says the failure that it catches.

## Block by block

### Block 1: the helper

```ts
const run = (events: ApiEvent[], start: Item[] = []) => events.reduce(applyEvent, start);
```

- **What:** the whole turn in one line.
- **Why:** the reducer has the signature that `reduce` wants. No test harness is necessary.

### Block 2: live and saved give the same items

```ts
    expect(saved).toEqual(live);
```

- **What:** a thread from `GET /threads/{id}/messages` and the same turn as live events give equal items.
- **Why:** the page shows both with one view. If they differ, an old thread looks different after a reload.

### Block 3: the cases

| Test | The failure it catches |
|---|---|
| grows one assistant item from many text tokens | one bubble for each token |
| puts a result on its own tool card, found by the call id | results on the wrong card |
| starts a new assistant item after a tool card | text that jumps above a tool card |
| does not lose a result whose call is not on screen | a result that is dropped |
| shows an approval and an error as their own items | a hidden error |
| finds the last question and keeps only the items before it | Retry that keeps the failed answer |
| locks the input only while the last approval has no answer | a 409 from a send while paused |

### Block 4: the live view and the sources (lesson 36)

```ts
    expect(items.map((item) => item.kind)).toEqual(["tool", "tool", "screen"]); // under the newest
```

- **What:** two frames in one turn give one card with `frames: 2`, after the last tool card. A new
  question starts a new card. `sourcesOf` gives each source once. `withPending` adds the card.

## What can go wrong

| Symptom | Cause | Fix |
|---|---|---|
| `toEqual` fails on `error: undefined` | A saved row has no `error` field | `fromHistory` uses `row.error ?? false` |

## Try it
1. Add a test: two `tool_call` events with the same id. Decide what the screen must show. Check:
   `npm test` passes with your rule.
