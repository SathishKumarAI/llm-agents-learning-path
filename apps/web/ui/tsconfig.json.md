# `apps/web/ui/tsconfig.json`

## What this file does
It tells TypeScript 7.1.2 which files to check and how strictly. `npm run typecheck` uses it. It
does not build anything: Vite does the build.

## Why it exists
Without it, `tsc` does not know about JSX, the DOM or Vite's module rules. A type error then
reaches the browser as a crash, not CI as a failed step.

## How to think about it
One file, not the three files of Vite's template. The UI is one small app, so one set of rules is
enough. It covers `src` and `vite.config.ts`.

## Block by block

### Block 1: the language and the modules

```json
"target": "ES2022",
"lib": ["ES2023", "DOM", "DOM.Iterable"],
"module": "ESNext",
"moduleResolution": "bundler",
"jsx": "react-jsx",
"types": ["vite/client", "node"],
```

- **What:** modern JavaScript, the browser's types, and imports resolved as Vite resolves them.
- **Why `ES2023` in `lib`:** `chat.ts` uses `findLast` and `findLastIndex`, which are ES2023.
- **Why `"node"` in `types`:** `vite.config.ts` reads `process.env.AGENT_API`. It runs in Node.
- **How to think:** `lib` is what the code can call. `target` is what the output looks like.

### Block 2: strict checks, no output

```json
"strict": true,
"noUnusedLocals": true,
"noUnusedParameters": true,
"noFallthroughCasesInSwitch": true,
"verbatimModuleSyntax": true,
"allowImportingTsExtensions": true,
"skipLibCheck": true,
"noEmit": true
```

- **What:** strict types, no unused names, and no files written.
- **Why `allowImportingTsExtensions`:** `vite.config.ts` imports `./src/config.ts` with its
  extension. Without the extension, Vite 8 warned that the import is not supported by
  `configLoader: 'native'`. TypeScript accepts the extension only with this option and `noEmit`.
- **Why `verbatimModuleSyntax`:** a type import must say `import type`. Then the bundler can drop
  it without a guess.
- **Why `skipLibCheck`:** it skips the `.d.ts` files of the packages. Their errors are not ours.

## What can go wrong

| Symptom | Cause | Fix |
|---|---|---|
| `An import path can only end with a '.ts' extension when 'allowImportingTsExtensions' is enabled.` | The option was removed | Put it back, or drop the extension in `vite.config.ts` |
| `Cannot find name 'process'.` | `"node"` was removed from `types` | Put it back |

## Try it
1. Add `const x: number = "a";` to `src/main.tsx`. Run `npm run typecheck`. Check: it fails with
   TS2322. Remove the line.
