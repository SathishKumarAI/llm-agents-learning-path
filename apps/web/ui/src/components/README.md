# `apps/web/ui/src/components`

The parts of the page. Each one shows data that it gets as props. None of them calls the API.

## Change -> file

| Change | File |
|---|---|
| The thread list, New chat, the delete button | `Sidebar.tsx` |
| Which item shows as what, Markdown, the scroll to the end | `MessageList.tsx` |
| A tool call: name, arguments, result, ok or error colour | `ToolCard.tsx` |
| The Approve and Reject question | `ApprovalCard.tsx` |
| The input, Enter and Shift+Enter, the model picker, Send, Stop, Retry | `Composer.tsx` |
| Tests of the two cards in a DOM | `cards.test.tsx` |
