# `lessons/09_permissions/main.py`

## What this file does
It runs the lesson 08 bug-fix task with the shell tool added, and asks a person (on the terminal)
before each call that the policy marks "ask".

## Why it exists
This is the permission prompt of a terminal coding agent, in about 40 lines. Lesson 30 puts the
same loop behind a nicer prompt in the CLI. Lesson 36 shows it as a card in the website.

## How to think about it
An interrupt turns one `invoke` into a conversation between your code and the agent:

1. `invoke(task)` runs until it needs an answer, then returns `__interrupt__`.
2. Your code asks a person.
3. `invoke(Command(resume=answer))` runs until the next question or the end.

Repeat until there is no `__interrupt__`. The agent's state waits in the checkpointer between steps.

## Block by block

### Block 1: ask the person

```python
def ask_person(request: dict, read: Callable[[str], str]) -> tuple[list[dict], list[tuple]]:
    """Show each paused call and read y / n / a. Return the decisions and the "always" calls."""
    decisions: list[dict[str, Any]] = []
    always: list[tuple[str, dict]] = []
    for action in request["action_requests"]:
        answer = read(f"\n  ALLOW {action['name']}({action['args']})? [y]es [n]o [a]lways: ")
        answer = answer.strip().lower()[:1]
        if answer in ("y", "a"):
            decisions.append({"type": "approve"})
            if answer == "a":
                always.append((action["name"], action["args"]))
        else:
            decisions.append({"type": "reject", "message": "The person said no to this call."})
    return decisions, always
```

- **What:** one question for each paused call. `y` and `a` approve; anything else rejects.
- **Why `read` is an argument:** the real run passes `input`. A test passes a fake person with
  fixed answers. The function does not know the difference.
- **Why an empty answer is "no":** a person who presses Enter by mistake must not run a command.
  The safe answer is the default.
- **Why show the full `args`:** the person must see exactly what will run: the whole command, the
  whole edit. A short summary can hide the dangerous part.
- **Why the reject has a message:** the model reads it. "The person said no" tells it to stop and
  ask, not to try the same call again.

### Block 2: the pause and resume loop

```python
def run(agent: Any, policy: Policy, task: str, read: Callable[[str], str]) -> dict:
    """Run the task. Each time the agent pauses, ask the person, then resume."""
    thread = {"configurable": {"thread_id": "lesson-09"}}
    result = agent.invoke({"messages": [("user", task)]}, thread)
    while "__interrupt__" in result:
        decisions, always = ask_person(result["__interrupt__"][0].value, read)
        # Before the resume: the resumed run goes on to later calls, and they must see the rule.
        for name, args in always:
            policy.always_allow(name, args)
        result = agent.invoke(Command(resume={"decisions": decisions}), thread)
    return result
```

- **What:** the same `thread_id` for each call, so the resume finds the paused state.
- **Why `while` and not `if`:** one task can pause many times (an edit, then a command).
- **Why the rule goes in before the resume:** the first version added it after. But the resumed run
  does not stop after the one approved call. It goes on, and the model's next call (the same
  command again) was checked before the rule existed. A test with one "a" answer failed with
  `IndexError: pop from empty list`: the fake person was asked a second time.
- **Is it safe to change the rule while a call is paused?** The middleware checks `when()` again on
  resume, and now it says "allow". Measured: the paused call still runs with the approve decision.

### Block 3: the agent

```python
def make_agent(model: Any, root: Path, policy: Policy) -> Any:
    tools = [*make_file_tools(root), make_shell_tool(root)]
    return build_agent(
        model,
        tools,
        system_prompt=SYSTEM,
        middleware=permission_middleware(policy, tools),
        checkpointer=InMemorySaver(),  # a paused run is saved here until the person answers
    )
```

- **What:** the lesson 08 tools plus the shell, behind the permission middleware.
- **Why `InMemorySaver`:** the simplest checkpointer. It lives in memory and is gone when the
  program stops. Lesson 10 uses SQLite, so a chat survives a restart.

### Block 4: the task

```python
# `python -m pytest` puts the project folder on sys.path, so `import shop` works.
TASK = "Run `python -m pytest -q`. Fix the bug it shows with edit_file. Then run it again."
```

- **Why `python -m pytest` and not `pytest`:** the first run said `pytest -q`. Plain `pytest` could
  not import `shop`, so the agent spent 5 minutes and 4 questions on the environment. With
  `python -m pytest`, the run took 15 s and 1 question.

### Block 5: the output encoding

```python
# On Windows, piped output uses cp1252, which cannot print some model text (like "−").
sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[attr-defined]
```

- **Why:** the model wrote a Unicode minus sign. With piped output on Windows, `print` raised
  `UnicodeEncodeError` and the demo crashed after the work was done.

## Try it

1. Answer `n` to every question. Check: `pricing.py line 3` still shows the bug.
