# `apps/web/ui/src/components/MessageList.tsx`

## What this file does
It shows the conversation: a user bubble, an assistant answer in Markdown, a tool card, an
approval card, a notice or an error. It scrolls to the newest item. It does not own the items
(`useChat.ts`) or the Markdown parser (`streamdown`).

## Why it exists
One `switch` on `item.kind` decides which component shows which item. Each kind has one place.

## How to think about it
The item types in `chat.ts` are a union. The `switch` has one case for each kind. If a new kind
comes, TypeScript shows that this file needs a case.

## Block by block

### Block 1: Markdown with code colour

```tsx
const code = createCodePlugin({ themes: [CODE_THEME, CODE_THEME] });
```

```tsx
                <Streamdown
                  plugins={{ code }}
                  shikiTheme={[CODE_THEME, CODE_THEME]}
                  isAnimating={busy && i === items.length - 1}
                >
```

- **What:** `streamdown` renders Markdown that is not complete yet, for example a code block with
  no closing fence. The code plugin colours code with Shiki's `catppuccin-mocha` theme.
- **Why `streamdown`, not `react-markdown`:** `react-markdown` had no release since 2025-03-07.
  `docs/STACK.md` asks for a release in the last 6 months. `streamdown` 2.8.3 is from 2026-12-14.
- **Why the same theme two times:** the pair is light and dark. The page is always dark.
- **Measured (2026-12-19):** the code is plain at 0 ms and coloured at 500 ms. Shiki loads the
  language in the background.

### Block 2: scroll to the newest item

```tsx
  useEffect(() => {
    // Braces: Chromium's scrollIntoView now returns a Promise, and an effect may return only
    // a clean-up function. The short arrow form crashed the list ("destroy is not a function").
    end.current?.scrollIntoView({ block: "end" });
  }, [items]);
```

- **What:** after each change of the items, the last row comes into view.
- **Why braces:** the first version was `useEffect(() => end.current?.scrollIntoView(...))`. React
  logged "useEffect must not return anything besides a function". Then it threw
  Vitest did not, because no test renders `MessageList`. jsdom has no `scrollIntoView` at all.
  Vitest did not, because jsdom's `scrollIntoView` returns nothing.
- **How to think:** an arrow with no braces returns its value. In an effect, write braces.

### Block 3: an error is an alert

```tsx
              <p key={i} role="alert" className="rounded-lg border border-ctp-red px-3 py-2 text-sm text-ctp-red">
```

- **What:** a screen reader reads an error when it shows.
- **Why a notice is not an alert:** "Stopped." is what the person asked for. It is not news.

### Block 4: room at the end (lesson 36)

```tsx
      <div ref={end} className="h-10 shrink-0" />
```

- **What:** the scroll anchor has a height of 40 px.
- **Why:** the scroll to the end stops at the anchor, so the list's own bottom padding never
  showed. Measured at 375 px wide (2026-12-19): the last item was 17 px from the input before, and
  56 px after.
- **The live view:** a `screen` item shows as `ScreenCard`.

### Block 5: the cost line (lesson 39)

```tsx
<p key={i} className="text-xs text-ctp-overlay1">
  {usageText(item)}
</p>
```

- **What:** a small line under the answer: tokens and cost.
- **Why `overlay1`:** it is a detail, not part of the answer. Measured in Chromium (2026-12-19):
  `rgb(127, 132, 156)` on the Mocha base.

## What can go wrong

| Symptom | Cause | Fix |
|---|---|---|
| `TypeError: destroy is not a function` | An effect returns a value | Use braces in the effect |
| Code with no colour | Shiki still loads, or the `@source` line in `theme.css` is missing | Wait 0.5 s. Check `theme.css` |
| Lines like "1 2 3" on one line | Markdown joins single new lines into one paragraph | Expected Markdown |

## Try it
1. Ask "Show a Python function that adds two numbers, in a code block." Check: the keyword `def`
   is mauve, `rgb(203, 166, 247)`.
