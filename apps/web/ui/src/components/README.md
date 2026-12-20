# `apps/web/ui/src/components`

The parts of the page. Each one shows data that it gets as props. None of them calls the API.

## Change -> file

| Change | File |
|---|---|
| The thread list, New chat, the delete button | `Sidebar.tsx` |
| Which item shows as what, Markdown, the scroll to the end | `MessageList.tsx` |
| A tool call: name, main argument, result, ok or error colour, the sources of `search_files` | `ToolCard.tsx` |
| The live browser view: the newest frame and its URL | `ScreenCard.tsx` |
| The names of the thread's files above the input | `FileList.tsx` |
| The Approve and Reject question | `ApprovalCard.tsx` |
| The input, Enter and Shift+Enter, Attach, the model picker, Send, Stop, Retry | `Composer.tsx` |
| Tests of the cards in a DOM | `cards.test.tsx` |
