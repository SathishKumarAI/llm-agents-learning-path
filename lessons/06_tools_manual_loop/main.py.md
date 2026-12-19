# `lessons/06_tools_manual_loop/main.py`

## What this file does
It defines two tools and `run_agent()`, the agent loop, in about 30 lines. Then it asks two
questions and prints each message of the loop.

## Why it exists
Every agent framework hides this loop. If you write it once, you can read any agent's trace and
know which part failed: the model's choice, the tool, or the loop.

## How to think about it
An agent is a `while` loop around a model call. Each turn the model either answers (stop) or asks
for tools (run them, add the results, go again). Everything else (memory, permissions, subagents)
is a change to one of three places: what goes **into** the model, what the **tool** does, or when
the loop **stops**.

## Block by block

### Block 1: made-up data

```python
# Made-up cities, so the model cannot answer from memory and must call the tool.
POPULATIONS = {"Avalon": 312_450, "Brightwater": 48_210, "Cedar Falls": 1_204_900}
```

- **Why made-up:** with "Tokyo", the model could answer from training and skip the tool. Then a
  test could not tell if the tool works. With "Avalon", only the tool knows.

### Block 2: a safe calculator

```python
def _eval(node: ast.AST) -> float:
    if isinstance(node, ast.Constant) and isinstance(node.value, int | float):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in _OPS:
        left, right = _eval(node.left), _eval(node.right)
        if isinstance(node.op, ast.Pow) and abs(right) > 100:
            raise ValueError("exponent is too large (limit 100)")
        return _OPS[type(node.op)](left, right)
    if isinstance(node, ast.UnaryOp) and type(node.op) in _OPS:
        return _OPS[type(node.op)](_eval(node.operand))
    raise ValueError("only numbers and + - * / % ** ( ) are allowed")
```

- **What:** walks the parsed expression and allows only numbers and arithmetic.
- **Why not `eval(expression)`:** the expression is written by the model, and the model can be led
  by a web page or a file (prompt injection). `eval("__import__('os').system(...)")` runs any
  command. In the real run, the model sent `city_population(city="Avalon")` to the calculator.
  With `eval`, that would be a function call chosen by the model.
- **Why the exponent limit:** `9 ** 999999` is valid arithmetic, but it takes a very long time and
  much memory. A tool must not let one call stop the whole program.
- **How to think:** each tool input is untrusted input from the internet. Allow a small, known set.

### Block 3: the tools

```python
@tool
def calculator(expression: str) -> str:
    """Do arithmetic. Example: "(2 + 3) * 4". Use it for every calculation."""
    ...

@tool
def city_population(city: str) -> int:
    """Return the population of a city in the company database."""
    for name, people in POPULATIONS.items():
        if name.lower() == city.strip().lower():
            return people
    raise KeyError(f"unknown city {city!r}; known cities: {', '.join(POPULATIONS)}")
```

- **What:** `@tool` turns each function into a `BaseTool` with a name, a description (the docstring)
  and an argument schema (the type hints).
- **Why the docstring is short and exact:** it is the only text that the model reads about the tool.
  "Use it for every calculation" tells the model **when** to use it.
- **Why the error lists the known cities:** the model reads the error. A good error message tells
  it what to do next, like a good error for a person.
- **Why `.strip().lower()`:** models send "avalon", "Avalon " and "AVALON". Be tolerant on input.

### Block 4: the loop

```python
for _ in range(max_steps):
    reply = llm.invoke(messages)
    messages.append(reply)
    if not reply.tool_calls:  # no tool asked for: this is the answer
        return str(reply.content), messages

    for call in reply.tool_calls:
        chosen = by_name.get(call["name"])
        try:
            if chosen is None:
                raise LookupError(f"no tool named {call['name']}")
            result = str(chosen.invoke(call["args"]))
        except Exception as error:  # the model reads the error and can try again
            result = f"Error: {error}"
        messages.append(ToolMessage(content=result, tool_call_id=call["id"]))

raise RuntimeError(f"no answer after {max_steps} model calls")
```

- **`model.bind_tools(tools)`** (just above): sends the tool schemas with each call. Without it,
  the model does not know the tools exist.
- **`if not reply.tool_calls`:** the stop rule. No tool asked for means the text is the answer.
- **`by_name.get(...)` and the `LookupError`:** a model can name a tool that does not exist (in a
  test: `delete_files`). The loop never runs a name it does not know.
- **`except Exception`:** a tool error becomes a message, not a crash. The model can fix its input
  and try again. This is the one place where a broad `except` is right: the error goes somewhere
  useful.
- **`ToolMessage(..., tool_call_id=call["id"])`:** links each result to its call. Providers reject
  a history where a tool call has no matching result.
- **`max_steps` and the `RuntimeError`:** a model can call tools forever. Each call costs time and
  money. The limit is the brake.
- **How to think:** three exits from the loop, and each is on purpose: an answer, the step limit,
  or an error the model could not fix.

## Try it

1. Delete `messages.append(reply)`. Run the tests. Check: the tool test fails. Then explain why the
   model needs its own tool call in the history.
2. Set `max_steps=1`. Run the Avalon question. Check: you get the `RuntimeError`.
