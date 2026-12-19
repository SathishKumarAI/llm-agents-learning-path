"""A calculator tool that does arithmetic only. It never runs model text as code.

Owns: the calculator tool and its safe expression evaluator.
Does not own: other tools (one tool family per file in agentkit/tools/).
"""

import ast
import operator

from langchain_core.tools import tool

_OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
    ast.USub: operator.neg,
}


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


@tool
def calculator(expression: str) -> str:
    """Do arithmetic. Example: "(2 + 3) * 4". Use it for every calculation."""
    # Never eval() model output: the model text is untrusted. Parse it, allow only arithmetic.
    result = _eval(ast.parse(expression, mode="eval").body)
    return str(int(result)) if float(result).is_integer() else str(result)
