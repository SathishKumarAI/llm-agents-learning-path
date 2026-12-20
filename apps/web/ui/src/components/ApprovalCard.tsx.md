# `apps/web/ui/src/components/ApprovalCard.tsx`

## What this file does
It shows a paused turn: each call that waits for the person's yes, with its arguments, and the
Approve and Reject buttons. After an answer, it shows "Approved." or "Rejected.". `useChat.ts`
does the `/resume` call.

## Why it exists
The web agent's writes need a yes (`apps/web/api/agent_web/agent.py`). The `approval` event is the
question. This card is the place to answer it.

## How to think about it
The card has two states. No answer: buttons. An answer: text, and no buttons. So a second click
cannot send a second resume, which the API refuses with 409.

## Block by block

### Block 1: what the agent asks

```tsx
      {card.requests.map((request, i) => (
        <div key={i} className="mb-2">
          <span className="font-mono text-ctp-mauve">{request.name}</span>
```

- **What:** one row for each paused call: the tool name, then its arguments as JSON.
- **Why the arguments:** the person must see the path and the content before they say yes.

### Block 2: the answer replaces the buttons

```tsx
      {done ? (
        <p className={card.answer === "approve" ? "text-ctp-green" : "text-ctp-red"}>
          {card.answer === "approve" ? "Approved." : "Rejected."}
        </p>
      ) : (
```

- **What:** after a click, the buttons go.
- **Why:** the test "has no buttons after an answer, so a second resume cannot be sent" checks it.

### Block 3: the buttons

```tsx
          <button
            type="button"
            disabled={busy}
            onClick={() => onAnswer("approve")}
            className={`${button} bg-ctp-green text-ctp-crust`}
          >
```

- **What:** Approve is filled green. Reject is a red outline. Both are real `<button>`s with text.
- **Why `type="button"`:** a button in a form sends the form by default.
- **One card for all calls:** one click answers each paused call of the turn the same way.

### Block 4: the question (lesson 36)

```tsx
          {request.description && (
            <p className="my-1 text-ctp-text">{request.description.split("\n")[0]}</p>
          )}
```

- **What:** the policy's question, like "Click 'Buy now' in the browser? It can buy, pay, send or
  delete.". Only the first line: the default text of other tools repeats the arguments.
- **Why:** the first live run showed only `"ref": "f2e5"` for a click. A person cannot judge that.

## What can go wrong

| Symptom | Cause | Fix |
|---|---|---|
| `422 Send 1 decisions, one for each paused call.` | The decisions do not match the requests | `useChat.ts` makes one decision for each request |
| No card after a reload of a paused thread | The API has no `/pending` route | Lesson 34 exercise 1 |

## Try it
1. Ask "Write the number 36 to answer.txt." Click Reject. Check: the file does not exist, and the
   card says "Rejected.".
