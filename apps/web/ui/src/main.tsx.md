# `apps/web/ui/src/main.tsx`

## What this file does
It mounts `App` into `#root` and loads the theme. It owns nothing else: the state is in
`useChat.ts` and the layout is in `App.tsx`.

## Why it exists
`index.html` loads this file. Something must call React's `createRoot` one time.

## How to think about it
The entry point does as little as it can. If it grows, a part of it belongs in another file.

## Block by block

### Block 1: the mount

```tsx
createRoot(document.getElementById("root") as HTMLElement).render(
  <StrictMode>
    <App />
  </StrictMode>,
);
```

- **What:** React draws `App` into the empty `div`.
- **Why `StrictMode`:** in dev, React runs each effect two times. A missing clean-up then shows
  early. So the dev log shows `GET /models` two times. The build runs it one time.
- **Why `as HTMLElement`:** `getElementById` can give `null`. The `div` is in `index.html`, so
  we tell TypeScript that it exists.

### Block 2: the theme

```tsx
import "./theme.css";
```

- **What:** Vite puts the Tailwind output and the Catppuccin tokens on the page.
- **How to think:** the CSS loads one time, here, not in each component.

## What can go wrong

| Symptom | Cause | Fix |
|---|---|---|
| The page has no colours | The `theme.css` import was removed | Put it back |
| Each request shows two times in the dev log | `StrictMode` in dev | Expected |

## Try it
1. Remove `<StrictMode>`. Run `npm run dev` and open the page. Check: the API log shows one
   `GET /models`, not two. Put it back.
