# `apps/web/ui/src/theme.css`

## What this file does
It is the one place for each colour of the web UI: Catppuccin Mocha as Tailwind theme tokens. It
also sets the page background and the keyboard focus ring. Layout and spacing are in the
components.

## Why it exists
The user's rule is Catppuccin Mocha everywhere. With all colours in one file, one edit changes the
whole UI. The CLI has the same idea in `apps/cli/agent_cli/app.tcss`.

## How to think about it
Tailwind 4.3.5 makes a class for each `--color-*` token in `@theme`. So `--color-ctp-mauve` gives
`bg-ctp-mauve`, `text-ctp-mauve` and `border-ctp-mauve`. A component never writes a hex code.

## Block by block

### Block 1: Tailwind and the renderer's classes

```css
@import "tailwindcss";

/* Tailwind must see the classes inside the Markdown renderer's own components. */
@source "../node_modules/streamdown/dist/*.js";
@source "../node_modules/@streamdown/code/dist/*.js";
```

- **What:** Tailwind reads our files, and also the built files of streamdown.
- **Why `@source`:** Tailwind skips `node_modules`. Without these lines, the classes of the code
  block and the tables do not exist.

### Block 2: the Catppuccin tokens

```css
--color-ctp-crust: #11111b;
--color-ctp-mantle: #181825;
--color-ctp-base: #1e1e2e;
```

- **What:** the Mocha colours that the UI uses, from crust to mauve.
- **Why the `ctp-` prefix:** `--color-base` gives `text-base`, which is already Tailwind's font
  size class. The prefix keeps the names apart.
- **How to think:** add a token here first, then use its class.

### Block 3: the names that streamdown uses

```css
/* The shadcn/ui names that streamdown's classes use (bg-muted, border-border, ...). */
--color-background: var(--color-ctp-base);
--color-foreground: var(--color-ctp-text);
--color-muted: var(--color-ctp-mantle);
```

- **What:** streamdown uses shadcn/ui token names. We map each one to a Catppuccin token.
- **Why:** we did not add shadcn/ui, but its names must still exist. Then the code blocks are
  Mocha too.

### Block 4: the focus ring

```css
@layer base {
  :focus-visible {
    outline: 2px solid var(--color-ctp-mauve);
    outline-offset: 2px;
  }
}
```

- **What:** a mauve ring on each control that the keyboard reaches (WCAG 2.4.7).
- **Why `@layer base`:** first, the rule had no layer. A rule with no layer wins over each
  Tailwind layer. So it beat the textarea's `focus:outline-none`. A screenshot showed a square
  ring inside the rounded input box. In `base`, the utility wins, and the box shows the ring.
- **Measured:** after the fix, Tab gave the focused button `solid`, `rgb(203, 166, 247)`, `2px`.

## What can go wrong

| Symptom | Cause | Fix |
|---|---|---|
| A square ring inside the rounded input | `:focus-visible` is outside `@layer base` | Put it back in the layer |
| Code blocks are white or grey | The shadcn names are missing | Keep Block 3 |
| A class like `bg-ctp-mauve` has no effect | The token is not in `@theme` | Add the token |

## Try it
1. Change `--color-ctp-mauve` to `#f5c2e7` (Mocha pink). Check: the New chat button, the Send
   button and the focus ring all change. Change it back.
