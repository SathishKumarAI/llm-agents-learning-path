# `lessons/20_plugins/main.py`

## What this file does
It installs the `warranty-desk` plugin into a temp agent home, prints its review, enables it, asks
two support questions, and disables it.

## Why it exists
It shows the whole life of a plugin in one run, in the order a careful person does it: install,
read, enable, use, remove.

## How to think about it
After `merge`, the agent cannot tell that a skill, a tool or a hook came from a plugin. That is the
point: plugins are only a way to package the parts from lessons 15 to 19.

## Block by block

### Block 1: the agent from the enabled plugins

```python
skills, hooks, servers = merge(registry.enabled(env=ENV))
async with mcp_tools(servers) as tools:
    agent = build_agent(
        model,
        [*tools, *make_skill_tools(skills)],
        system_prompt="You are a support agent for Brightwater Bikes.\n\n"
        + skills_prompt(skills),
        middleware=[hook_middleware(hooks, home)],
    )
```

- **What:** the MCP tools, the skill tools, the skill menu in the prompt, and the hooks.
- **Why `async with`:** MCP tools are async, so the agent uses `ainvoke`, and the hook middleware
  needs its async path (the bug this lesson found).

### Block 2: one conversation, two turns

```python
history: list = []
for question in QUESTIONS:
    history.append(("user", question))
    messages = (await agent.ainvoke({"messages": history}))["messages"]
    history = list(messages)
```

- **What:** the second question ("here is the photo") is sent with the whole first exchange, so the
  agent knows which claim it is about.
- **Why not a checkpointer:** two turns in one process; a list is enough (lesson 10 for more).

### Block 3: review before enable

```python
review = load_plugin(home / "plugins" / name, env=ENV).review()
print(textwrap.indent(review, "  "))
registry.enable(name)
```

- **What:** prints each hook command and server command, with full paths, before anything runs.

## Try it

1. Remove the `registry.enable(name)` line. Check: Step 3 has no skills, no tools and no hooks.
