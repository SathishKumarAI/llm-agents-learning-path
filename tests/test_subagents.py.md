# `tests/test_subagents.py`

## What this file does
It tests the two promises of a subagent tool: the subagent sees only its task, and the supervisor
sees only the final answer.

## Why it exists
Both promises are about what is **not** passed. A bug that leaks the supervisor's history into the
subagent would still give right answers, but it would cost tokens and break the isolation. Only a
test that looks at the messages can see it.

## Block by block

### Block 1: the subagent sees only the task

```python
supervisor_model = fake_model(tool_call("coder", {"task": "Fix line 3"}), "All fixed.")
supervisor = build_agent(supervisor_model, [tool])
supervisor.invoke({"messages": [("user", "a long request with many details")]})

assert [m.content for m in worker_model.calls[0]] == ["Fix line 3"]
```

- **What:** the user's long request does not reach the subagent. Only "Fix line 3" does.

### Block 2: the supervisor sees one result

```python
second_call = supervisor_model.calls[1]
assert [m.type for m in second_call] == ["human", "ai", "tool"]
assert second_call[-1].content == "found it"
```

- **What:** the subagent made a tool call of its own, but the supervisor's second call has only
  three messages: its question, its call, and one result.

## Try it

1. Change `make_subagent_tool` to return `str(messages)` instead of the last message. Check: the
   "supervisor sees one tool result" test fails.
