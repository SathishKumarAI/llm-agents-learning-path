# `lessons/24_real_chrome/login.html`

## What this file does
A sign-in form (email, password, button) and a link to Wikipedia.

## Why it exists
It holds the two things that the lesson's rules are for: a password field that the agent must never
type into, and a link to a site that the person has not approved.

## Block by block

```html
<input id="password" type="password">
```

- **What:** the browser tool reads the element's `type`. For `password` it refuses to type.

```html
<a href="https://en.wikipedia.org/wiki/Bicycle">Bicycles on Wikipedia</a>
```

- **What:** a click starts a navigation to a new site. The site gate asks the person first.
