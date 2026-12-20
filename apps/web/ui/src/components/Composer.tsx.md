# `apps/web/ui/src/components/Composer.tsx`

## What this file does
The input at the bottom of the page: the question, the model picker, Send or Stop, and Retry. It
owns the keys and the text that is being typed. `useChat.ts` owns what Send, Stop and Retry do.

## Why it exists
The keys of a chat input have rules that people expect: Enter sends, Shift+Enter is a new line.
They are in one place.

## How to think about it
Three states. Busy: Stop shows instead of Send. Locked (an approval waits): Send is off and the
placeholder says why. Idle: Send and, after a question, Retry.

## Block by block

### Block 1: the keys

```tsx
  const onKey = (event: KeyboardEvent<HTMLTextAreaElement>) => {
    // isComposing: the Enter that ends an IME word (Japanese, Chinese) must not send.
    if (event.key === "Enter" && !event.shiftKey && !event.nativeEvent.isComposing) {
      event.preventDefault();
      submit();
    }
  };
```

- **What:** Enter sends. Shift+Enter keeps the browser's default: a new line.
- **Why `isComposing`:** with an IME, Enter picks a word. Without this check, it sends half a question.
- **Measured (2026-12-19):** "a", Shift+Enter, "b" gave the value `"a\nb"`, and nothing was sent.

### Block 2: the lock

```tsx
          placeholder={props.locked ? "Approve or reject the call first." : "Ask the agent..."}
```

- **What:** while an approval waits, the placeholder tells the person what to do.
- **Why:** a message to a paused thread is a 409 from the API. The page stops it before the request.

### Block 3: labels for each control

```tsx
        <label htmlFor="question" className="sr-only">
          Your question
        </label>
```

- **What:** the textarea and the model picker have labels that only a screen reader reads.
- **Why:** a placeholder is not a label. Tests find the box with `get_by_label("Your question")`.

### Block 4: the model picker

```tsx
          <select
            id="model"
            value={props.model}
            onChange={(event) => props.onModel(event.target.value)}
```

- **What:** the names come from `GET /models`. The picked name goes with each message and resume.
- **Why a native `<select>`:** it has keyboard support and a phone's own picker with no script.

### Block 5: Attach (lesson 36)

```tsx
          <input
            ref={picker}
            type="file"
            accept={UPLOAD_ACCEPT}
            className="hidden"
```

- **What:** a hidden file input, opened by a real Attach button. The button takes focus and
  Enter like any button.
- **Why `event.target.value = ""`:** a second pick of the same file must fire `onChange` again.

## What can go wrong

| Symptom | Cause | Fix |
|---|---|---|
| Enter makes a new line | `preventDefault` removed | Put it back |
| The picker is empty | `GET /models` failed | Read the red banner. Start the API |
| `422 Unknown model ...` | The name is not in `WEB_MODELS` | Restart the API with the name in `WEB_MODELS` |

## Try it
1. Type a question in three lines with Shift+Enter, then press Enter. Check: one user bubble with
   three lines.
