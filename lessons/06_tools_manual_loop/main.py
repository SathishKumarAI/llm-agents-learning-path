"""Lesson 06: tools, and the agent loop written by hand. This loop is what every agent is.

Owns: the demo tools and run_agent() for lesson 06.
Does not own: the production agent loop (lesson 07 uses create_agent).

Run:  uv run python lessons/06_tools_manual_loop/main.py
"""

import ast
import operator
import sys
from collections.abc import Sequence

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_core.tools import BaseTool, tool

from agentkit import config
from agentkit.models import get_model

# Made-up cities, so the model cannot answer from memory and must call the tool.
POPULATIONS = {"Avalon": 312_450, "Brightwater": 48_210, "Cedar Falls": 1_204_900}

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


@tool
def city_population(city: str) -> int:
    """Return the population of a city in the company database."""
    for name, people in POPULATIONS.items():
        if name.lower() == city.strip().lower():
            return people
    raise KeyError(f"unknown city {city!r}; known cities: {', '.join(POPULATIONS)}")


TOOLS: list[BaseTool] = [calculator, city_population]
SYSTEM = "You are a careful assistant. Use the tools for facts and arithmetic. Answer briefly."


def run_agent(
    model: BaseChatModel,
    question: str,
    tools: Sequence[BaseTool] = TOOLS,
    max_steps: int = 6,
) -> tuple[str, list[BaseMessage]]:
    """The agent loop: call the model; run each tool it asks for; repeat until it answers."""
    by_name = {t.name: t for t in tools}
    llm = model.bind_tools(tools)
    messages: list[BaseMessage] = [SystemMessage(SYSTEM), HumanMessage(question)]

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


def show(messages: list[BaseMessage]) -> None:
    for m in messages[1:]:
        calls = getattr(m, "tool_calls", None)
        print(f"  {m.type:>5}: {calls if calls else m.content}")


def main(argv: list[str]) -> None:
    model = get_model(argv[1] if len(argv) > 1 else config.LLM_MODEL, temperature=0)
    for question in [
        "What is the population of Avalon plus Brightwater?",
        "What is the population of Atlantis?",
    ]:
        print(f"--- {question} ---")
        answer, messages = run_agent(model, question)
        show(messages)
        print("ANSWER:", answer)


if __name__ == "__main__":
    main(sys.argv)
