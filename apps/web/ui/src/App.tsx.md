# `apps/web/ui/src/App.tsx`

## What this file does
It is the page layout. With no login, it shows the login page (lesson 37). Else it shows the
sidebar on the left, the conversation in the middle, and the input at the bottom. On a phone, the sidebar is a full-screen panel that the Menu button opens. It owns only
the open state of that panel. `useChat.ts` owns the chat state.

## Why it exists
The layout is one concern. The components do not know where they are on the page.

## How to think about it
Two layouts, one tree. At `md` (768 px) and up, the sidebar is always there. Below it, the sidebar
is `hidden` until `menu` is true. Then it is `fixed inset-0` over the page.

## Block by block

### Block 0: the login gate (lesson 37)

```tsx
export function App() {
  const session = useSession();
  // The chat mounts only after a login, so its first requests already have the token.
  return session ? <Chat user={session.name} /> : <LoginPage />;
}
```

- **What:** no session, the login page. A session, the chat. A 401 ends the session in
  `api.ts`, and this renders the login page again.
- **Why the chat mounts after the login:** `useChat` asks for the threads and the models when it
  mounts. Before a login, both would be a 401.
- **Log out:** the Sidebar's button stops a running turn, takes the thread out of the URL, and
  calls `endSession()`. The next user does not open the last user's thread from the URL.

### Block 1: the sidebar on a phone and on a desktop

```tsx
      <aside
        className={`${menu ? "fixed inset-0 z-10 flex" : "hidden"} flex-col bg-ctp-mantle md:static md:flex md:w-64 md:shrink-0 md:border-r md:border-ctp-surface0`}
      >
```

- **What:** the `md:` classes win at desktop width, so `menu` has no effect there.
- **Why not a drawer library:** one boolean and Tailwind classes do it.
- **Measured (2026-12-19):** at 375 px, `document.documentElement.scrollWidth` was 375 with the
  menu, a thread with open tool cards, and a code block.

### Block 2: open a thread closes the menu

```tsx
  const openThread = (id: string | null) => {
    setMenu(false);
    void chat.open(id);
  };
```

- **What:** on a phone, a click on a thread shows that thread, not the menu.
- **Why `void`:** `open` returns a promise. Its errors go to `chat.problem`, so nothing awaits it here.

### Block 3: the scroll box

```tsx
        <div className="min-h-0 flex-1 overflow-y-auto">
          <MessageList items={chat.items} busy={chat.busy} onAnswer={chat.answer} />
        </div>
```

- **What:** only the conversation scrolls. The input stays at the bottom.
- **Why `min-h-0`:** a flex child does not get smaller than its content by default. Without it,
  the page scrolls, not the box.

### Block 4: derived state

```tsx
          locked={waitsForApproval(chat.items)}
          canRetry={lastQuestion(chat.items) !== null}
```

- **What:** the lock and Retry come from the items. No second state can disagree with them.

### Block 5: files above the input (lesson 36)

```tsx
        <FileList files={chat.files} uploading={chat.uploading} />
```

- **What:** the names of the thread's files show above the input. `Composer` has the Attach
  button.

## What can go wrong

| Symptom | Cause | Fix |
|---|---|---|
| The whole page scrolls, the input goes off screen | `min-h-0` removed | Put it back |
| A sideways scroll at 375 px | A child with no `min-w-0` or `break-words` | `main` has `min-w-0`. Check the new child |

## Try it
1. Open the page at 375 px wide (browser dev tools). Click Menu, then a thread. Check: the menu
   closes and the thread shows.
