# `src/agentkit/testing.py`

## What this file does
It gives a fake chat model that accepts tools (`ToolCallingFake`), and two helpers to build one:
`fake_model(...)` and `tool_call(...)`.

## Why it exists
The LangChain fakes (`GenericFakeChatModel`, `FakeMessagesListChatModel`) raise
`NotImplementedError` on `bind_tools` (measured on 2026-12-19, langchain-core 1.9.5). Every agent
calls `bind_tools`. So with no fake of our own, no agent could be tested without a real model.

## How to think about it
A fake model is a script: "on call 1 say X, on call 2 say Y". It also records what it received.
Then a test can check both sides: what the model "said", and what the code sent to it.

## Block by block

### Block 1: the fake

```python
class ToolCallingFake(FakeMessagesListChatModel):
    calls: list[list[BaseMessage]] = []

    def bind_tools(self, tools: Sequence[Any], **kwargs: Any) -> "ToolCallingFake":  # type: ignore[override]
        return self

    def _generate(self, messages: list[BaseMessage], *args: Any, **kwargs: Any) -> Any:
        self.calls.append(list(messages))
        return super()._generate(messages, *args, **kwargs)
```

- **What:** a `FakeMessagesListChatModel` with two changes. `bind_tools` returns the same model (the
  fake does not need the schemas). `_generate` records each input list before it replies.
- **Why `_generate` and not `invoke`:** `invoke`, `stream` and `batch` all go through `_generate`.
  One place records all of them.
- **Why `list(messages)`:** a copy. If the caller changes its list later, the record does not change.

### Block 2: the helpers

```python
def tool_call(name: str, args: dict, call_id: str = "call_1") -> AIMessage:
    return AIMessage(content="", tool_calls=[{"name": name, "args": args, "id": call_id}])


def fake_model(*replies: AIMessage | str) -> ToolCallingFake:
    messages: list[BaseMessage] = [AIMessage(r) if isinstance(r, str) else r for r in replies]
    return ToolCallingFake(responses=messages, calls=[])
```

- **What:** `tool_call` builds the message that a real model sends when it wants a tool.
  `fake_model` turns strings into answers.
- **Why `calls=[]` on each new fake:** it makes "one record for each fake" clear in the code.
  Pydantic also copies a mutable default, so without it the test still passes (measured). A test
  checks the rule either way.

## What can go wrong

| Problem | Cause | Fix |
|---|---|---|
| A test passes, but the code called the model too many times | The fake does not fail at the end of its script. It starts again at reply 1 (measured) | Check `len(model.calls)` in tests where the call count matters |

## Try it

1. Make `fake_model("only one")` and call `invoke` 2 times. Check: the second call also returns
   "only one".
