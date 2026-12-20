# `apps/web/ui/src/session.ts`

## What this file does
It holds the login state of the page: the access token, the user name, and why the last session
ended. `startSession()`, `endSession()` and the `useSession()` hook. It does not send the login
request (`api.ts`) or show the form (`components/LoginPage.tsx`).

## Why it exists
`api.ts` must add the token to each request, and end the session on a 401. `App.tsx` must show
the login page when there is no session. Both read one small store, with no React context.

## How to think about it
Where can a page keep a token? Each choice has a trade.

| Place | After a reload | Readable by a script on the page (XSS) | Sent to other sites by itself (CSRF) |
|---|---|---|---|
| A JavaScript variable | Gone: log in again | Yes, while the page is open | No |
| `sessionStorage` (this file) | Kept, in this tab only | Yes | No |
| `localStorage` | Kept, in all tabs, for ever | Yes | No |
| `HttpOnly` cookie | Kept | No | Yes, so it needs a CSRF defence |

We use `sessionStorage`. A reload keeps the open chat (lesson 36 puts the thread in the URL), and
the token goes when the tab closes. The trade is XSS: a script that runs on the page can read the
token. A variable does not stop that either: the same script can call `fetch` with the page's
own code. So the real XSS defence is to have no XSS bug. React escapes plain text. Model text goes
through streamdown's Markdown renderer, so review its HTML settings before a public launch. A
token that lives 15 minutes limits the damage.

An `HttpOnly` cookie is the stronger choice for a public site. It needs `SameSite`, a CSRF token
and a cookie route on the API. That is an exercise, not this lesson.

## Block by block

### Block 1: read once, at the start

```ts
function load(): Session | null {
  try {
    const raw = window.sessionStorage.getItem(SESSION_KEY);
    return raw ? (JSON.parse(raw) as Session) : null;
  } catch {
    return null; // storage is off (a private window can refuse it): log in each time
  }
}
```

- **What:** the session from the last reload of this tab, or none.
- **Why `try`:** a browser can refuse storage. The page must still work, with a login each time.

### Block 2: one value, and listeners

```ts
let current: Session | null = load();
let notice = ""; // why the last session ended, for the login page
const listeners = new Set<() => void>();
```

- **What:** the state lives in the module. `set()` changes it, writes storage, and calls each
  listener.
- **Why a cached `current`:** `useSyncExternalStore` calls `getSession` on each render. It must
  give the same object back until the state changes, or React renders for ever.

### Block 3: the hook

```ts
export const useSession = () => useSyncExternalStore(subscribe, getSession);
```

- **What:** React's own hook for a store outside React. A component renders again when the
  session starts or ends.
- **Other option, not used:** a React context with a provider. It needs more code, and `api.ts`
  is not a component, so it could not read a context.

## What can go wrong

| Symptom | Cause | Fix |
|---|---|---|
| Logged out after each reload | The browser refuses `sessionStorage` | Allow site data, or accept a login on each reload |
| A second tab asks for a login | `sessionStorage` is for one tab | That is the design. Use `localStorage` to share, and accept the longer life |

## Try it
1. Log in, then run `sessionStorage.getItem("agent-web.session")` in the browser console. Check:
   you see the token. Close the tab, open the page again. Check: the login page.
