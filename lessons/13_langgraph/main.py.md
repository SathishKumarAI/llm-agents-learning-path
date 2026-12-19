# `lessons/13_langgraph/main.py`

## What this file does
It builds a "support desk" graph with LangGraph: classify the question, send it to a data or a
policy specialist (or a polite reply), check the answer with code, and retry once with feedback.

## Why it exists
Real agent systems are not one loop. They have steps that must happen in order, checks that must
not be skipped, and limits. A graph makes that shape explicit and visible.

## How to think about it
Draw the boxes and arrows first. Each box is a function of the state. Each arrow is either fixed
(`add_edge`) or chosen by a function (`add_conditional_edges`). Then write each box as a small
function, and test the paths, not the boxes one by one.

## Block by block

### Block 1: the state

```python
class DeskState(TypedDict):
    # Every key exists once classify has run. A node returns only the keys it changes.
    question: str
    route: Route
    answer: str
    problem: str | None  # why the last answer failed the check, or None
    tries: int
```

- **What:** the data that moves through the graph.
- **Why `problem` is in the state:** the check writes it, the conditional edge reads it, and the
  specialist uses it as feedback on the retry. State is how nodes talk to each other.
- **Why a total `TypedDict`:** the first version used `total=False`, and pyright reported 10
  errors, one for each read of an optional key. Every key is set by the first node, so the type can
  say they exist.

### Block 2: the check

```python
def check(route: Route, answer: str) -> str | None:
    """Code, not a model: a data answer needs a number; a policy answer cites a real handbook."""
    if route == "data" and not re.search(r"\d", answer):
        return "a data answer must contain the number from the query"
    cited = set(re.findall(r"\[([\w-]+\.md)", answer))
    if route == "policy" and not cited & SOURCES:
        return "a policy answer must end with the handbook file it came from, in brackets"
    return None
```

- **What:** returns `None` (pass) or a reason (fail).
- **Why `cited & SOURCES`:** the first version matched any `[name.md]`. In the live run,
  `llama3.1:8b` wrote `[source.md]` (it copied my prompt's placeholder) and passed. Now the name
  must be one of the real handbook files.
- **Why the reason is a full sentence:** it goes back to the specialist as feedback. "must end with
  the handbook file it came from" tells it how to fix the answer.

### Block 3: the specialist node, with feedback

```python
def specialist_node(state: DeskState) -> dict[str, Any]:
    text = state["question"]
    if state.get("problem"):  # the retry: tell the specialist what was wrong
        text += f"\n\nYour last answer did not pass the check: {state['problem']}."
    result = specialists[state["route"]].invoke({"messages": [("user", text)]})
    return {"answer": str(result["messages"][-1].content), "tries": state["tries"] + 1}
```

- **What:** runs the right specialist agent (a lesson 07 agent with lesson 11 or 12 tools).
- **Why an agent inside a node:** a node can be any function, also a whole agent. This is how graphs
  combine smaller agents.
- **Why `tries + 1` here:** the count goes up each time a specialist runs, so the limit counts real
  attempts.

### Block 4: the edges

```python
graph.add_conditional_edges(
    "check", after_check, {"done": END, "retry": "specialist", "give_up": "give_up"}
)
```

- **What:** after `check`, `after_check(state)` returns a label, and the map turns the label into
  the next node.
- **Why a label map:** `draw_mermaid()` uses the labels on the arrows ("done", "retry"). The picture
  then explains the graph.

### Block 5: the classifier

```python
def model_classifier(model: Any) -> Callable[[str], Route]:
    structured = model.with_structured_output(Classification)
    rules = Classification.model_json_schema()["properties"]["route"]["description"]
    return lambda question: (
        structured.invoke(f"Classify this question.\n{rules}\n\n{question}").route
    )
```

- **What:** structured output (lesson 04) with the rules in the prompt (lesson 04's finding: the
  schema description does not reach the model with `json_schema`).
- **Why `build_desk` takes a function and not a model:** the tests pass `lambda q: "policy"`. The
  graph does not care where the route comes from.

## Try it

1. Print `desk.invoke({"question": "..."})` for a policy question. Check: the result has all five
   state keys.
