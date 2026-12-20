# `apps/web/ui/src/components/FileList.tsx`

## What this file does
The names of the files attached to the open thread, as a row above the input, and "Reading the
file..." while an upload runs. The list and the upload are in `useChat.ts`.

## Why it exists
The person must see which files the agent can search in this chat. Without the list, a question
about a file that is not attached gets "No files are attached" with no clue why.

## How to think about it
Nothing to show: no markup at all. Each file is one short name, with the size and the number of
parts in its `title`.

## Block by block

### Block 1: nothing when empty

```tsx
  if (files.length === 0 && !uploading) return null;
```

- **What:** a chat with no files shows no empty row above the input.

### Block 2: one name for each file

```tsx
          title={`${file.chars.toLocaleString()} characters in ${file.chunks} parts`}
```

- **What:** the name, cut with "..." when long. The `title` gives the size and the number of
  chunks.
- **Why `role="status"` on "Reading the file...":** a screen reader says it when it appears.

## What can go wrong

| Symptom | Cause | Fix |
|---|---|---|
| The list is empty after a server restart | The file stores are in memory | Attach the file again |

## Try it
1. Attach two files. Check: two names, and each `title` shows its own size.
