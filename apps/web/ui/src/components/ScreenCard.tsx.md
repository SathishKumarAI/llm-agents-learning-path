# `apps/web/ui/src/components/ScreenCard.tsx`

## What this file does
The live view card: the newest screenshot of the agent's browser, its URL, and the frame count.
It only shows an item. When a frame arrives and where the card goes is decided in `chat.ts`.

## Why it exists
Lesson 36 shows the person what the agent's browser sees. A snapshot in a tool card is text for
the model. A picture is for the person.

## How to think about it
The API sends each frame as base64 JPEG in a `screenshot` event. The card puts it in a `data:`
URL. There is no second request and no file on the server.

## Block by block

### Block 1: the picture

```tsx
      <img
        src={`data:image/jpeg;base64,${screen.data}`}
        alt={`The agent's browser at ${screen.url}`}
        className="block h-auto w-full border-t border-ctp-surface1"
      />
```

- **What:** the frame, full width of the card, with an `alt` text that names the page.
- **Why `w-full h-auto`:** the frame is 800 x 500. At 375 px it shrinks and keeps its shape, so
  the page does not scroll sideways (measured: `scrollWidth` 375).

### Block 2: the caption

```tsx
        <span className="min-w-0 flex-1 truncate font-mono text-xs" title={screen.url}>
          {screen.url}
        </span>
        <span className="shrink-0 text-xs">frame {screen.frames}</span>
```

- **What:** the URL, cut with "..." when long, and the frame number. The number shows that the
  card changed.
- **Measured (2026-12-19):** "frame 1" on `index.html` at 3.28 s, "frame 2" on `products.html` at
  5.56 s, in one turn.

## What can go wrong

| Symptom | Cause | Fix |
|---|---|---|
| A broken image | The data is not base64 JPEG | Check the `screenshot` event in the network panel |
| No card after a reload | Frames are not saved | Expected: the live view is for the turn that runs now |

## Try it
1. Change `frame {screen.frames}` to show the time of the frame. Check: `cards.test.tsx` still
   passes after you change its expected text.
