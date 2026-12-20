# `apps/web/ui/index.html`

## What this file does
It is the one HTML page of the UI. It holds an empty `#root` and loads `src/main.tsx`. React
makes all other markup.

## Why it exists
Vite starts from this file, in dev and in the build. Without it, there is no page to open.

## How to think about it
The page is empty until the script runs. Keep it small: each tag here is on each load.

## Block by block

### Block 1: the head

```html
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<meta name="color-scheme" content="dark" />
<title>Agent chat</title>
```

- **What:** UTF-8 text, the phone width, a dark page, and the tab's title.
- **Why `viewport`:** without it, a phone shows the page at desktop width, zoomed out. The 375 px
  check measured `scrollWidth` 375 with this tag.
- **Why `color-scheme: dark`:** the browser draws its own parts dark too: scroll bars and the
  select list of the model picker.
- **How to think:** the theme is always Catppuccin Mocha, so the page says "dark" from the start.

### Block 2: the body

```html
<div id="root"></div>
<script type="module" src="/src/main.tsx"></script>
```

- **What:** React mounts into `#root`. Vite changes the script path to the built file.

## What can go wrong

| Symptom | Cause | Fix |
|---|---|---|
| A blank page | A script error before the first render | Open the browser console |
| The page scrolls sideways on a phone | The `viewport` tag is missing | Put it back |

## Try it
1. Run `npm run build`, then open `dist/index.html` in an editor. Check: the script `src` now
   points to a file in `/assets/`.
