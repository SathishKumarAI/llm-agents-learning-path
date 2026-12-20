# `apps/web/ui/src/components/LoginPage.tsx`

## What this file does
The login form. Two modes: "Log in", and "Make a user" (register, then log in). It shows the
API's error in an alert, and the reason that the last session ended. It does not keep the token
(`session.ts`) or send requests itself (`api.ts`).

## Why it exists
Since lesson 37 every chat route needs a token. The page needs a place to get one.

## How to think about it
A login form is small, but it is the first thing a person sees. It must work with a keyboard, a
screen reader and a password manager.

| Need | How |
|---|---|
| A name for each field | A `<label>` around each input |
| A password manager fills it | `autoComplete="username"`, `"current-password"` or `"new-password"` |
| A screen reader hears the error | `role="alert"` on the error text |
| A screen reader hears why you are here | `role="status"` on the session notice |
| A visible focus ring | `theme.css` gives `:focus-visible` to every control |

The colours are Catppuccin Mocha tokens from `theme.css`: mantle for the card, mauve for the main
button, red for an error, yellow for a notice.

## Block by block

### Block 1: submit

```tsx
try {
  if (register) await api.register(name, password);
  startSession(await api.login(name, password));
} catch (e) {
  setError((e as Error).message);
  setBusy(false);
}
```

- **What:** in register mode, make the user, then log in. A new session makes `App` show the
  chat, so this component goes away. On an error, it stays, with the text.
- **Why no `setBusy(false)` after a success:** the component is gone. A state change on it would
  do nothing.

### Block 2: the browser checks first

```tsx
pattern="[a-z0-9_.\-]{3,40}"
title="3 to 40 characters: a to z, 0 to 9, dot, dash, underscore"
```

- **What:** the same rule as `USERNAME_PATTERN` in `config.py`. The browser says what is wrong
  before a request.
- **Why the API checks again:** the browser is not trusted. This only helps the person.

## What can go wrong

| Symptom | Cause | Fix |
|---|---|---|
| `409: This name is taken. Choose another one.` | Register with a name that exists | Log in, or choose another name |
| `403: Registration is off on this server.` | `WEB_REGISTER=0` | Ask the owner for a user |
| `429: ...` or "Slow down" | Five tries for one name in a short time | Wait the seconds in the text |

## Try it
1. Start the API and `npm run dev`. Press Tab once. Check: the focus is on Name, with a mauve ring.
