# `src/agentkit/tools/calculator.py`

## What this file does
It gives the `calculator` tool. The tool evaluates arithmetic (numbers and `+ - * / % ** ( )`) and
refuses everything else.

## Why it exists
Models are bad at exact arithmetic. A tool is exact. But the input is text written by the model,
and model text is untrusted: it can be steered by a web page, a file or a user. So the tool must
never run that text as code. It was written in lesson 06 and moved here in lesson 07, because
lesson 07 and the evals also use it.

## How to think about it
`eval(text)` asks "what does this code do?" and does it. That is too much power. `ast.parse(text)`
only builds a tree. Then our code walks the tree and allows only the node types it knows. Anything
else is an error. This is an **allow list**: name what is safe, refuse the rest. A deny list
("block `import`") always misses something.

## Block by block

### Block 1: the allowed operations

```python
_OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
    ast.USub: operator.neg,
}
```

- **What:** each allowed operator node, mapped to the Python function that does it.

### Block 2: walk the tree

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

- **What:** a number returns itself. An operation evaluates both sides, then applies the operator.
  Any other node (a name, a call, a list, an attribute) raises `ValueError`.
- **Why `isinstance(node.value, int | float)`:** `ast.Constant` also holds strings and `None`. Only
  numbers are allowed.
- **Why the exponent limit:** `9 ** 999999` is valid arithmetic, but it takes a long time and much
  memory. One tool call must not stop the program.
- **Why the error names what is allowed:** the model reads this error. In lesson 07 Step 3 the model
  sent `0.15 * result`, read this error, and sent `0.15 * 1204900`.

### Block 3: the tool

```python
@tool
def calculator(expression: str) -> str:
    """Do arithmetic. Example: "(2 + 3) * 4". Use it for every calculation."""
    # Never eval() model output: the model text is untrusted. Parse it, allow only arithmetic.
    result = _eval(ast.parse(expression, mode="eval").body)
    return str(int(result)) if float(result).is_integer() else str(result)
```

- **What:** parses the expression and returns the result as text.
- **Why `mode="eval"`:** it accepts one expression only, not statements like `import os`.
- **Why `str(int(result))` for whole numbers:** `312450 + 48210` gives `360660`, not `360660.0`.
- **About the docstring example:** in lesson 07, `llama3.1:8b` sent this exact example as its input.
  A docstring with no example was measured and was worse (4/6 against 5/6). So the example stays.
  See the lesson 07 README.

## Try it

1. Run `uv run python -c "from agentkit.tools.calculator import calculator; print(calculator.invoke({'expression': '2 ** 0.5'}))"`.
   Check: it prints `1.4142135623730951`.
