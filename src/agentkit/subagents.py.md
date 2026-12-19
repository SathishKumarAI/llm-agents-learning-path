# `src/agentkit/subagents.py`

## What this file does
`make_subagent_tool(name, description, agent)` turns an agent into a tool. The tool runs the agent on
one task and returns only the agent's final answer.

## Why it exists
The CLI and the website can hand big jobs (a wide search, a long test run) to a subagent, so the
main conversation stays small. This is the one function for that.

## How to think about it
A subagent call is like calling a function in another process: arguments in (the task), one return
value out (the answer). Nothing else crosses. That is the whole benefit, and also the whole risk:
if the subagent misunderstood, the supervisor sees only a confident summary.

## Block by block

### Block 1: the tool

```python
def run(task: str) -> str:
    messages = agent.invoke({"messages": [("user", task)]})["messages"]
    if on_done:
        on_done(messages)  # for logs and token counts; the supervisor never sees these
    return str(messages[-1].content)

return StructuredTool.from_function(run, name=name, description=description)
```

- **What:** a new run of the agent with only the task. The last message is the answer.
- **Why a new run each time:** the subagent has no checkpointer, so it has no memory between calls.
  Each task starts clean. To give it memory, pass a checkpointer and a thread ID.
- **Why `StructuredTool.from_function` and not `@tool`:** the name and description are arguments. With
  `@tool`, each subagent would need its own function.
- **Why `on_done`:** the subagent's steps are hidden from the supervisor by design. A log still needs
  them: to count tokens (lesson 14) and to see why a subagent failed.

## Try it

1. Make an explorer subagent and call its tool two times with related tasks. Check: the second call
   does not know about the first.
