# `apps/web/ui/package.json`

## What this file does
It names the web UI's npm packages, each at an exact version, and its four commands. It does
not hold the full tree of packages: `package-lock.json` holds that.

## Why it exists
npm reads this file to install the UI and to run its commands. Without it, `npm ci` in CI has
nothing to install, and `npm run build` does not exist.

## How to think about it
This file is the `pyproject.toml` of the UI. `dependencies` go to the browser. `devDependencies`
only build, check and test the code. Each version is exact (no `^`), so a new release cannot
change the build without a commit.

| Package | Version | Job |
|---|---|---|
| `react`, `react-dom` | 19.3.1 | The components and the DOM |
| `streamdown` | 2.8.3 | Markdown that is still streaming |
| `@streamdown/code` | 2.0.1 | Code colour with Shiki |
| `vite`, `@vitejs/plugin-react` | 8.4.4, 6.3.1 | The dev server and the build |
| `tailwindcss`, `@tailwindcss/vite` | 4.3.5 | The utility classes |
| `typescript` | 7.1.2 | The typecheck |
| `vitest`, `jsdom`, `@testing-library/react` | 5.1.2, 31.3.0, 16.3.3 | The tests |

## Block by block

### Block 1: the commands

```json
"scripts": {
  "dev": "vite",
  "build": "vite build",
  "typecheck": "tsc --noEmit",
  "test": "vitest run"
}
```

- **What:** `npm run dev` starts the dev server. The other three are the CI checks.
- **Why `tsc --noEmit`:** Vite removes the types but does not check them. Only `tsc` finds a
  type error. Vite builds the files, so `tsc` must not write any.
- **Why `vitest run`:** plain `vitest` waits for file changes. `run` tests once and exits, as CI
  needs.
- **How to think:** each command that CI runs is also a command that you can run locally.

### Block 2: the packages for the browser

```json
"dependencies": {
  "@streamdown/code": "2.0.1",
  "react": "19.3.1",
  "react-dom": "19.3.1",
  "streamdown": "2.8.3"
}
```

- **What:** React, and a Markdown renderer with code colour.
- **Why `streamdown` and not `react-markdown`:** the last release of `react-markdown` is from
  2025-03-07. `docs/STACK.md` asks for a release in the last 6 months. `streamdown` 2.8.3 is from
  2026-12-14.
- **Why `streamdown` also fits better:** it is made for streamed Markdown. A half-finished code
  fence or bold word shows well while the tokens arrive.
- **Why no shadcn/ui and no TanStack Query:** `docs/STACK.md` names them. Plain Tailwind and
  `fetch` do this lesson's job. Each package is code that you did not read.
- **How to think:** add a package only when the lesson needs it now.

## What can go wrong

| Symptom | Cause | Fix |
|---|---|---|
| `npm ci` fails: "package.json and package-lock.json ... are not in sync" | A version was changed by hand | Run `npm install` in `apps/web/ui`, commit both files |
| `npm run dev` says the port is in use | Another dev server has port 5173 | `npx vite --port 5735 --strictPort` |

## Try it
1. Run `npm outdated` in `apps/web/ui`. Check: each row shows a "Current" that is the same as
   this file's version.
