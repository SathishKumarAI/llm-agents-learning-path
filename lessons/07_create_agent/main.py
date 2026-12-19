"""Lesson 07: create_agent and middleware. The lesson 06 loop, as a library, with controls.

Owns: the demo for lesson 07.
Does not own: build_agent and its defaults (agentkit.agent), the calculator (agentkit.tools).

Run:  uv run python lessons/07_create_agent/main.py
"""

import sys
import time

from langchain.agents import create_agent
from langchain.agents.middleware import wrap_tool_call
from langchain_core.tools import tool

from agentkit import config
from agentkit.agent import build_agent
from agentkit.models import get_model
from agentkit.tools.calculator import calculator

# The same made-up data as lesson 06. Lessons do not import each other, so it is here again.
POPULATIONS = {"Avalon": 312_450, "Brightwater": 48_210, "Cedar Falls": 1_204_900}
SYSTEM = (
    "You are a careful assistant. Use the tools for facts and arithmetic. Use only tool results. "
    "If a tool says a city is unknown, say it is unknown. Answer briefly."
)


@tool
def city_population(city: str) -> int:
    """Return the population of a city in the company database."""
    for name, people in POPULATIONS.items():
        if name.lower() == city.strip().lower():
            return people
    raise KeyError(f"unknown city {city!r}; known cities: {', '.join(POPULATIONS)}")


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


def ask(agent, question: str) -> list:
    return agent.invoke({"messages": [("user", question)]})["messages"]


def main(argv: list[str]) -> None:
    model = get_model(argv[1] if len(argv) > 1 else config.LLM_MODEL, temperature=0)
    tools = [calculator, city_population]

    print("--- Step 1: create_agent with no middleware, a tool fails ---")
    plain = create_agent(model, tools, system_prompt=SYSTEM)
    try:
        ask(plain, "What is the population of Atlantis?")
    except KeyError as error:
        print("the whole run crashed:", repr(error))

    print("--- Step 2: build_agent (safe defaults) + our logging middleware ---")
    agent = build_agent(model, tools, system_prompt=SYSTEM, middleware=[log_tool_calls])
    for question in [
        "What is the population of Atlantis?",
        "What is the population of Avalon plus Brightwater?",
    ]:
        print(f"Q: {question}")
        print("A:", ask(agent, question)[-1].content)

    print("--- Step 3: stream the steps of one run ---")
    for step in agent.stream(
        {"messages": [("user", "What is 15% of the population of Cedar Falls?")]},
        stream_mode="updates",
    ):
        for node, update in step.items():
            for message in (update or {}).get("messages", []):
                shown = getattr(message, "tool_calls", None) or message.content
                print(f"  {node:>5} -> {message.type}: {shown}")


if __name__ == "__main__":
    main(sys.argv)
