# Lesson 13: LangGraph, your own graph

## Goal

At the end of this lesson, you can:

1. Build a graph with `StateGraph`: a typed state, nodes, edges and conditional edges.
2. Mix model nodes (classify, answer) with plain code nodes (check) in one flow.
3. Add a loop that retries with feedback, and stop it with a limit.
4. Draw the graph, and read a run as a path through it.

## Concept

`create_agent` (lesson 07) is one fixed graph: model, tools, model, tools. Some jobs need a
different shape: send each question to the right specialist, check the answer with code, and try
again if the check fails. You build that shape with LangGraph.

```mermaid
graph TD;
  __start__([start]) --> classify;
  classify -.->|route = other| other;
  classify -.->|route = data or policy| specialist;
  specialist --> check;
  check -.->|done| __end__([end]);
  check -.->|retry, tries < 2| specialist;
  check -.->|tries = 2| give_up;
  other --> __end__;
  give_up --> __end__;
```

This picture is the real graph: `desk.get_graph().draw_mermaid()` prints it (the lesson prints it
on each run).

| Part | What it is | Here |
|---|---|---|
| State | A typed dict that every node reads | `DeskState`: question, route, answer, problem, tries |
| Node | A function: state in, a dict of changes out | `classify`, `specialist`, `check`, `other`, `give_up` |
| Edge | "after A, run B" | `specialist` to `check` |
| Conditional edge | A function picks the next node | after `check`: done, retry or give up |

**A node returns only what it changes.** `check_node` returns `{"problem": ...}`. LangGraph merges
that into the state. The other keys keep their values.

**Code where code is enough.** `check` is a regular expression, not a model. It is fast, free, and
the same each time. Use a model only where you need judgment (here: the route, the answer).

## Code walk

| File | What it does |
|---|---|
| `main.py` | `DeskState`, `check`, `build_desk` (the graph), `model_classifier`, the demo |
| `test_main.py` | Each path through the graph, with scripted specialists and a fixed route |

## Run it

```bash
uv run python lessons/13_langgraph/main.py ollama:qwen38-27b
```

Real runs on 2026-12-19, `temperature=0`:

| Question | `qwen38-27b` (56.5 s) | `llama3.1:8b`, first run | `llama3.1:8b`, after the fix |
|---|---|---|---|
| How many high-priority tickets are still open? | data: "3 ... still open" | data: right | data: right |
| How long do I have to return an accessory? | policy: "60 days ... [returns.md]" | policy: "60 days ... **[source.md]**" | policy: "60 days ... [returns.md]" |
| Write me a poem about the sea. | **other**: the polite reply | **policy**: a poem made of handbook facts | policy: a poem again |

### What the runs found

1. **My check was too weak.** The first check only tested the shape `[name.md]`. `llama3.1:8b`
   copied the placeholder `[source.md]` from my own prompt, and the check passed it. Now the cited
   name must be a real handbook file (`SOURCES`). A test with `[source.md]` and `[products.md]`
   failed first, then passed. The prompt now says "the file name from the result's
   (source: ...) line" instead of a placeholder.
2. **A check catches a bad format, not a bad route.** The poem went to "policy". The poem ended
   with a real file name, so the check passed. To fix routing, improve the classifier (examples in
   the prompt, or a stronger model). `qwen38-27b` routed it right.

## What can go wrong

| Problem | Cause | Fix |
|---|---|---|
| `KeyError: 'tries'` in a node | A node reads a key that no node has set yet | Set it in the first node (`classify_node` sets `tries` and `problem`) |
| pyright: `"tries" is not a required key` | `TypedDict(total=False)` makes every key optional | Use a total `TypedDict`; nodes return `dict[str, Any]` changes |
| The graph never ends | A loop with no limit | Count tries in the state and stop at `MAX_TRIES` |
| `GraphRecursionError: Recursion limit of 10007 reached without hitting a stop condition` | A loop with no exit. The default limit in LangGraph 1.3.5 is 10007 steps (measured), so a bad loop runs a long time first | Count tries in the state; pass `{"recursion_limit": 50}` to fail fast |
| A wrong route passes every check | The check tests the answer, not the route | Test the classifier on its own, with a key |

## Exercises

1. Add three example questions with their routes to the classifier prompt. Run with
   `llama3.1:8b`. Check: the poem goes to `other` (measured with "How many orders in May?" -> data,
   "Can I return a worn helmet?" -> policy, "Tell me a joke" -> other: all 3 demo questions right).
2. Add a node `log` between `check` and the end that prints the state. Check: `draw_mermaid()`
   shows the new node.
3. Set `MAX_TRIES = 1`. Check: the "sent back once" test now fails, and `give_up` runs instead.

Next: lesson 14, multi-agent: a supervisor and subagents.
