# `apps/web/ui/src/components/ToolCard.tsx`

## What this file does
One tool call as a card: the tool's name and state in the title, the arguments and the result
inside. The card is closed until the person opens it. `chat.ts` decides when a result arrives.

## Why it exists
The person must see what the agent did, but not every line of every file it read. A closed card
shows the name and the state. One click shows the rest.

## How to think about it
The state comes from the item. No result yet: "running" (yellow). A result: "ok" (green). A
result with `error`: "error" (red). The colours are the CLI's (`apps/cli/agent_cli/app.tcss`).

## Block by block

### Block 1: the state

```tsx
  const state = tool.result === undefined ? "running" : tool.error ? "error" : "ok";
  const colour = { running: "text-ctp-yellow", ok: "text-ctp-green", error: "text-ctp-red" }[state];
```

- **What:** one word and one colour for each state.
- **Why a word and a colour:** colour alone fails for a person who cannot see red and green.

### Block 2: closed by default

```tsx
    // <details> is closed by default and opens with Enter or Space: no script needed.
    <details className="rounded-lg border border-ctp-surface1 bg-ctp-mantle text-sm">
```

- **What:** the browser's own disclosure element.
- **Why not a button and state:** `<details>` has keyboard support, and a screen reader says
  "collapsed" or "expanded". No code.
- **Measured (2026-12-19):** the cards showed "read_file ok" and "calculator ok".

### Block 3: long results

```tsx
          <pre
            className={`max-h-64 overflow-auto whitespace-pre-wrap break-words font-mono text-xs ${colour}`}
          >
```

- **What:** a long file scrolls inside the card, at most 16 rem high.
- **Why `break-words`:** a long line wraps. At 375 px, the page did not scroll sideways.

## What can go wrong

| Symptom | Cause | Fix |
|---|---|---|
| A card stays "running" | No `tool_result` with the same id | See `chat.ts` `withResult` |

## Try it
1. Ask for a file that does not exist. Check: the card says "error" in red.
