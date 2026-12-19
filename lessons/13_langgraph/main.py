"""Lesson 13: LangGraph. Build your own graph: classify, route, answer, check, and retry once.

Owns: the desk graph (state, nodes, edges) and the demo run for lesson 13.
Does not own: the specialist agents' tools (agentkit.tools.sql, agentkit.rag).

Run:  uv run python lessons/13_langgraph/main.py [model]
"""

import re
import sys
import tempfile
from collections.abc import Callable
from pathlib import Path
from typing import Any, Literal, TypedDict

from langgraph.graph import END, START, StateGraph
from pydantic import BaseModel, Field

from agentkit import config
from agentkit.agent import build_agent
from agentkit.models import get_embeddings, get_model
from agentkit.rag import build_store, load_markdown, make_search_tool
from agentkit.sample_data import build_shop_db
from agentkit.tools.sql import make_sql_tools

Route = Literal["data", "policy", "other"]
MAX_TRIES = 2
OTHER_REPLY = "I can help with orders, products, tickets and shop policies. Please ask about those."
# The files that a policy answer may cite. A citation of any other name is invented.
SOURCES = {p.name for p in config.HANDBOOK_PATH.glob("*.md") if p.name != "README.md"}


class DeskState(TypedDict):
    # Every key exists once classify has run. A node returns only the keys it changes.
    question: str
    route: Route
    answer: str
    problem: str | None  # why the last answer failed the check, or None
    tries: int


def check(route: Route, answer: str) -> str | None:
    """Code, not a model: a data answer needs a number; a policy answer cites a real handbook."""
    if route == "data" and not re.search(r"\d", answer):
        return "a data answer must contain the number from the query"
    cited = set(re.findall(r"\[([\w-]+\.md)", answer))
    if route == "policy" and not cited & SOURCES:
        return "a policy answer must end with the handbook file it came from, in brackets"
    return None


def build_desk(classify: Callable[[str], Route], specialists: dict[str, Any]) -> Any:
    """The graph: classify -> (data | policy | other) -> check -> (retry | end)."""

    def classify_node(state: DeskState) -> dict[str, Any]:
        return {"route": classify(state["question"]), "tries": 0, "problem": None}

    def specialist_node(state: DeskState) -> dict[str, Any]:
        text = state["question"]
        if state.get("problem"):  # the retry: tell the specialist what was wrong
            text += f"\n\nYour last answer did not pass the check: {state['problem']}."
        result = specialists[state["route"]].invoke({"messages": [("user", text)]})
        return {"answer": str(result["messages"][-1].content), "tries": state["tries"] + 1}

    def check_node(state: DeskState) -> dict[str, Any]:
        return {"problem": check(state["route"], state["answer"])}

    def give_up_node(state: DeskState) -> dict[str, Any]:
        return {"answer": f"I could not give a checked answer ({state['problem']})."}

    def after_check(state: DeskState) -> str:
        if state["problem"] is None:
            return "done"
        return "retry" if state["tries"] < MAX_TRIES else "give_up"

    graph = StateGraph(DeskState)
    graph.add_node("classify", classify_node)
    graph.add_node("specialist", specialist_node)
    graph.add_node("check", check_node)
    graph.add_node("other", lambda state: {"answer": OTHER_REPLY})
    graph.add_node("give_up", give_up_node)
    graph.add_edge(START, "classify")
    graph.add_conditional_edges(
        "classify",
        lambda state: "other" if state["route"] == "other" else "specialist",
        {"specialist": "specialist", "other": "other"},
    )
    graph.add_edge("specialist", "check")
    graph.add_conditional_edges(
        "check", after_check, {"done": END, "retry": "specialist", "give_up": "give_up"}
    )
    graph.add_edge("other", END)
    graph.add_edge("give_up", END)
    return graph.compile()


class Classification(BaseModel):
    route: Route = Field(
        description="data: orders, products, customers, tickets, numbers from the database. "
        "policy: returns, warranty, shipping, battery care, repairs. other: anything else."
    )


def model_classifier(model: Any) -> Callable[[str], Route]:
    structured = model.with_structured_output(Classification)
    rules = Classification.model_json_schema()["properties"]["route"]["description"]
    return lambda question: (
        structured.invoke(f"Classify this question.\n{rules}\n\n{question}").route
    )


def main(argv: list[str]) -> None:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[attr-defined]
    model = get_model(argv[1] if len(argv) > 1 else config.LLM_MODEL, temperature=0)
    db = build_shop_db(Path(tempfile.mkdtemp()) / "shop.sqlite")
    store = build_store(load_markdown(config.HANDBOOK_PATH), get_embeddings())
    specialists = {
        "data": build_agent(
            model,
            make_sql_tools(db),
            system_prompt="Call list_tables, then query. Answer in one sentence with the number.",
        ),
        "policy": build_agent(
            model,
            [make_search_tool(store)],
            system_prompt="Call search_handbook. Answer in one sentence. End with the file "
            "name from the result's (source: ...) line, in brackets.",
        ),
    }
    desk = build_desk(model_classifier(model), specialists)
    print(desk.get_graph().draw_mermaid())
    for question in [
        "How many high-priority tickets are still open?",
        "How long do I have to return an accessory?",
        "Write me a poem about the sea.",
    ]:
        state = desk.invoke({"question": question})
        print(f"Q: {question}\n  route={state['route']} tries={state.get('tries', 0)}")
        print(f"  A: {state['answer']}")


if __name__ == "__main__":
    main(sys.argv)
