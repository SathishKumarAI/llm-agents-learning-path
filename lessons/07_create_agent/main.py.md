# `lessons/07_create_agent/main.py`

## What this file does
It runs the same tools as lesson 06 through `create_agent` (Step 1), through `build_agent` with a
logging middleware (Step 2), and as a stream of steps (Step 3).

## Why it exists
A real agent needs controls: what to do when a tool fails, when to stop, what to log. This file
shows each control once, with the real output.

## How to think about it
Do not change the loop to add a feature. Add a middleware. The loop stays the same, and each
feature lives in one small function that you can test alone.

## Block by block

### Block 1: our own middleware

```python
@wrap_tool_call
def log_tool_calls(request, handler):
    """Our own middleware: print each tool call, its result or its error, and the time."""
    call = request.tool_call
    start = time.perf_counter()
    try:
        result = handler(request)  # run the tool (and any middleware inside this one)
    except Exception as error:
        # ToolErrorMiddleware is outside this one, so a failed call arrives here as an exception.
        print(f"  [tool] {call['name']}({call['args']}) raised {type(error).__name__}")
        raise
    ms = (time.perf_counter() - start) * 1000
    print(f"  [tool] {call['name']}({call['args']}) -> {result.content!r} in {ms:.1f} ms")
    return result
```

- **What:** `@wrap_tool_call` turns a function into middleware. `request.tool_call` is the call
  (name, args, id). `handler(request)` runs the tool. You can run code before and after it.
- **Why `try` / `except` / `raise`:** the first version had no `try`. In the real run the Atlantis
  call printed **nothing**: the tool raised, `handler` raised, and the print line never ran. The
  error middleware is outside this one, so it turned the error into a message later. A logger that
  skips failures hides the calls you most need to see. A test now checks it.
- **Why `raise` and not `return`:** this middleware only logs. It must not change what happens.
  `raise` passes the error on to `ToolErrorMiddleware`, unchanged.
- **How to think:** middleware is like a Python decorator around a function call. Ask: what does my
  code see when the inner call **succeeds**, and what when it **fails**?

### Block 2: Step 1, no middleware

```python
plain = create_agent(model, tools, system_prompt=SYSTEM)
try:
    ask(plain, "What is the population of Atlantis?")
except KeyError as error:
    print("the whole run crashed:", repr(error))
```

- **What:** `create_agent` with no middleware. The tool raises `KeyError`, and the run stops.
- **Why it is here:** to see the default. Many people expect the error to go to the model. In
  LangChain 1.7.0 it does not (measured).

### Block 3: Step 2, safe defaults

```python
agent = build_agent(model, tools, system_prompt=SYSTEM, middleware=[log_tool_calls])
```

- **What:** `build_agent` (from `agentkit.agent`) adds `ToolErrorMiddleware` and
  `ModelCallLimitMiddleware` before your middleware.

### Block 4: Step 3, stream the steps

```python
for step in agent.stream(
    {"messages": [("user", "What is 15% of the population of Cedar Falls?")]},
    stream_mode="updates",
):
    for node, update in step.items():
        for message in (update or {}).get("messages", []):
            shown = getattr(message, "tool_calls", None) or message.content
            print(f"  {node:>5} -> {message.type}: {shown}")
```

- **What:** `stream_mode="updates"` gives one item each time a node finishes: `{"model": ...}` or
  `{"tools": ...}`, with the new messages.
- **Why `getattr(...)`:** a `ToolMessage` has no `tool_calls`. The first version used
  `message.tool_calls` and crashed with `AttributeError` on the first tool result.
- **How to think:** this is what a terminal agent shows while it works. Lesson 29 uses the same
  stream to draw a panel for each step.

## Try it

1. Move `log_tool_calls` so it runs outside the error middleware: build the agent with
   `create_agent(model, tools, middleware=[log_tool_calls, ToolErrorMiddleware(error_to_message)])`.
   Check: a failed call now prints `-> 'Error: ...'`, not `raised KeyError`.
