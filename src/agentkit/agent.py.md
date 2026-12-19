# `src/agentkit/agent.py`

## What this file does
`build_agent()` calls `create_agent` with two default middleware: tool errors go to the model, and
the number of model calls has a limit.

## Why it exists
`create_agent` with no middleware crashes the whole run when one tool raises, and it has no call
limit (both measured in lesson 07). Each app would need the same two fixes. One function gives
them to all.

## How to think about it
Defaults must be safe. A person who forgets an option must get the safe behaviour, not the risky
one. So the safe middleware is on by default, and the caller adds more.

## Block by block

### Block 1: the error text

```python
def error_to_message(error: Exception, request: Any) -> str:
    """Turn a tool exception into text that the model can read and act on."""
    return f"Error: {error}"
```

- **What:** the `on_error` function for `ToolErrorMiddleware`. It gets the exception and the request.
- **Why "Error: " in front:** the model sees at once that the tool failed. The same text format as
  lesson 06, so the traces look the same.
- **Why not the traceback:** a traceback is long, costs tokens, and can show file paths. The message
  is enough for the model.

### Block 2: the defaults

```python
defaults: list[AgentMiddleware[Any, Any]] = [
    # create_agent re-raises tool exceptions by default, which ends the whole run.
    ToolErrorMiddleware(error_to_message),
    ModelCallLimitMiddleware(run_limit=max_model_calls),
]
return create_agent(
    model or get_model(),
    list(tools),
    system_prompt=system_prompt,
    middleware=[*defaults, *middleware],
    checkpointer=checkpointer,
)
```

- **What:** the defaults go first in the list, then the caller's middleware.
- **Why first:** the first middleware is the outermost. So the error middleware catches errors from
  the caller's middleware too. The cost: the caller's middleware sees a failed call as an exception
  (lesson 07, `log_tool_calls`).
- **Why `run_limit` and not `thread_limit`:** `run_limit` counts calls in one `invoke`. A thread
  limit (lesson 10, memory) counts calls in the whole conversation.
- **Why `MAX_MODEL_CALLS = 12`** (in `config.py`): lesson 06 tasks took at most 3 model calls. 12
  leaves room for real work and for retries after errors, and stops a loop before it costs much.
- **Why `checkpointer`:** lesson 10 passes one for memory. It is here now so that the signature does
  not change later.

### Block 3: the type

```python
middleware: Sequence[AgentMiddleware[Any, Any]] = (),
```

- **Why `[Any, Any]`:** `AgentMiddleware` is generic over its state type. Each prebuilt middleware
  has its own state type. With no type arguments, pyright reported the list as invalid. `Any`
  accepts each one.

## Try it

1. Call `build_agent(fake_model(*[tool_call("echo", {"text": "x"})] * 20), [echo], max_model_calls=5)`
   and invoke it. Check: `len(model.calls)` is 5.
