# `apps/web/ui/src/session.test.ts`

## What this file does
Vitest tests of the login state. The token goes in `sessionStorage` and in each request. A 401
ends the session, and a wrong password does not. A 429 shows the wait.

## Why it exists
The token is the key to every chat. These tests prove that the page sends it, forgets it at log
out, and goes back to the login form when the API says no.

## How to think about it
`fetch` is a mock (`vi.stubGlobal`), so the tests need no server. Each test starts logged out
(`endSession()` in `beforeEach`). The file runs in jsdom, which has `sessionStorage`.

## Block by block

### Block 1: a 401 with a token

```ts
startSession({ token: "old", name: "ada" });
fetchMock.mockResolvedValueOnce(reply(401, { detail: "Your session ended. Log in again." }));
await expect(api.listThreads()).rejects.toThrow("401: Your session ended. Log in again.");
expect(getSession()).toBeNull();
```

- **What:** the session ends, and its reason is kept for the login page.
- **Measured:** with the `endSession` line removed from `api.ts`, this test failed.

### Block 2: a 429

```ts
fetchMock.mockResolvedValueOnce(reply(429, { detail: "Slow down." }, { "retry-after": "6" }));
await expect(api.listThreads()).rejects.toThrow("Slow down. Try again in 6 s.");
```

- **What:** the wait comes from the `Retry-After` header, and the person stays logged in.

## Try it
1. Change `sessionStorage` to `localStorage` in `session.ts`. Check: the first test fails.
