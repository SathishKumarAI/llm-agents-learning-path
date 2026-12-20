# `apps/web/ui/src/components/LoginPage.test.tsx`

## What this file does
Vitest tests of the login form in a DOM: a login, a new user, an error in an alert, and the
notice that says why the last session ended.

## Why it exists
The tests find each control by its label or its role, as a screen reader does. If a label goes
away, the test fails.

## How to think about it
`vi.spyOn(api, "login")` replaces the request, so no server runs. The test checks the result
that matters: `getSession()` after the click.

## Block by block

### Block 1: an error the person sees

```tsx
vi.spyOn(api, "login").mockRejectedValue(new Error("401: Wrong name or password."));
render(<LoginPage />);
fill("ada", "wrong password!");
fireEvent.click(screen.getByRole("button", { name: "Log in" }));
expect((await screen.findByRole("alert")).textContent).toBe("401: Wrong name or password.");
```

- **What:** the API's text is in an element with `role="alert"`, and no session starts.

## Try it
1. Remove `role="alert"` from `LoginPage.tsx`. Check: the third test fails.
