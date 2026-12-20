# `apps/web/ui/src`

The code of the chat page. How to run it: [`../README.md`](../README.md).

## Change -> file

| Change | File |
|---|---|
| A colour token, the focus ring | `theme.css` |
| An API path, the code colour theme | `config.ts` |
| A route call, the text of an HTTP error | `api.ts` |
| The SSE wire format (blank lines, `data:` lines) | `sse.ts` |
| An event type, an item type, how an event changes the items | `chat.ts` |
| React state: the open thread, busy, Stop, Retry, the approval answer | `useChat.ts` |
| The layout: sidebar, conversation, input, the phone menu | `App.tsx` |
| The start of the app | `main.tsx` |
| A tool card, an approval card, the input, the thread list | `components/` |
| Tests | `sse.test.ts`, `chat.test.ts`, `components/cards.test.tsx` |

Behaviour is in `useChat.ts` and `chat.ts`. Markup is in `App.tsx` and `components/`. Colours are
only in `theme.css`.
