# `apps/web/ui/src/components/cards.test.tsx`

## What this file does
It renders `ToolCard` and `ApprovalCard` in a DOM (jsdom) with Testing Library. It checks what the
person sees and what the buttons send.

## Why it exists
`chat.test.ts` checks the items. This file checks that an item becomes the right markup: a closed
card, a red state, buttons that call `onAnswer`.

## How to think about it
Find elements the way a person does: by role and by name (`getByRole("button", { name: "Approve" })`).
If the label changes, the test fails, and so would a screen reader user.

## Block by block

### Block 1: a DOM for this file only

```tsx
// @vitest-environment jsdom
```

- **What:** this file runs in jsdom. The other tests run in Node, which is faster.
- **Why a comment, not the config:** only this file needs a DOM.

### Block 2: closed by default

```tsx
    expect(container.querySelector("details")?.open).toBe(false);
```

- **What:** a new tool card is closed.

### Block 3: the buttons

```tsx
    fireEvent.click(screen.getByRole("button", { name: "Approve" }));
    fireEvent.click(screen.getByRole("button", { name: "Reject" }));
    expect(onAnswer.mock.calls).toEqual([["approve"], ["reject"]]);
```

- **What:** each button sends its own answer.
- **Why `afterEach(cleanup)`:** each `render` adds to the same document. Without it, a test finds
  the buttons of the test before it.

### Block 4: the lesson 36 cards

```tsx
    expect(screen.getByRole("list", { name: "Sources" }).textContent).toBe("notes.md > Packing");
```

- **What:** a `search_files` card shows its sources while it is closed. The live view shows the
  frame as a `data:` image with the URL. The approval card shows the first line of its question.

## What can go wrong

| Symptom | Cause | Fix |
|---|---|---|
| `Found multiple elements with the role "button"` | No `cleanup` between tests | Keep `afterEach(cleanup)` |
| `document is not defined` | The jsdom comment is not on the first line | Put it on line 1 |

## Try it
1. Remove `disabled={busy}` from the Approve button. Add a test that renders with `busy={true}`
   and checks the button is disabled. Check: it fails. Put the line back.
