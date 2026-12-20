# `apps/web/ui/src/components/Sidebar.tsx`

## What this file does
The thread list: New chat, a button for each thread, and a delete button for each thread. It owns
only the markup. `useChat.ts` owns the list and the calls.

## Why it exists
The person must find an old chat and open it. `GET /threads` gives the list, newest first.

## How to think about it
Each row has two buttons: open, and delete. The open thread has `aria-current="page"`. The same
attribute gives it its colour, so the screen reader and the eye see the same state.

## Block by block

### Block 1: the current thread

```tsx
                aria-current={thread.id === current ? "page" : undefined}
                className="min-w-0 flex-1 truncate rounded-md px-2 py-1.5 text-left text-sm hover:bg-ctp-surface0 aria-[current=page]:bg-ctp-surface0"
```

- **What:** `aria-[current=page]:` is a Tailwind variant on the attribute.
- **Why `truncate` and `min-w-0`:** a long title gets "..." and does not push the delete button away.

### Block 2: delete asks first

```tsx
                aria-label={`Delete chat: ${title}`}
                title="Delete chat"
                onClick={() => {
                  if (window.confirm(`Delete "${title}"? You cannot undo this.`)) {
                    onDelete(thread.id);
                  }
                }}
```

- **What:** the button shows only a cross. The label says which chat it deletes.
- **Why `window.confirm`:** a delete cannot be undone. The native dialog has keyboard support with no code.

### Block 3: room for the focus ring

```tsx
      {/* p-1: a scroll box clips the focus ring of a button at its edge. */}
      <ul className="flex-1 space-y-1 overflow-y-auto p-1">
```

- **What:** 4 px of padding inside the scroll box.
- **Why:** a screenshot on 2026-12-19 showed the ring of the delete button cut at the right edge.
  The ring is 2 px, 2 px away from the button.

### Block 4: who is logged in, and Log out (lesson 37)

```tsx
<span className="min-w-0 flex-1 truncate text-ctp-subtext">{user}</span>
<button
  type="button"
  onClick={onLogout}
```

- **What:** the user name at the bottom of the list, and a Log out button. `App.tsx` decides what
  Log out does.
- **Why `truncate`:** a 40 character name must not push the button out of the sidebar.

## What can go wrong

| Symptom | Cause | Fix |
|---|---|---|
| A new chat is not in the list | The API saves a thread at its first message | Expected. It shows after the first send |
| The focus ring is cut at the edge | `p-1` removed from the list | Put it back |

## Try it
1. Press Tab until a delete button has the ring. Check: the whole ring shows. Press Enter. Check:
   the dialog asks first.
