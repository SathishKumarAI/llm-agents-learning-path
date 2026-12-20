# `apps/cli/agent_cli/app.py`

## What this file does
The Textual app: a scrolling log, a status line, an input line. On Enter, a worker runs one turn and
turns each event into a widget. `main()` is the `agent` command.

## Why it exists
It is the product: the place where lessons 06 to 28 become a tool that a person uses every day.

## Block by block

### Block 1: one turn in a worker

```python
@work(exclusive=True)
async def run_turn(self, text: str) -> None:
    ...
    prompt.disabled = True
```

- **Why a worker:** the app must keep drawing while the model thinks. `exclusive=True` stops a second
  turn from starting while one runs.
- **Why disable the input:** a question typed during a turn would mix two turns in one thread.

### Block 2: replies in time order

```python
if isinstance(event, Text):
    if reply is None:  # a new reply after each tool call, in time order
```

- **What:** text, then a tool panel, then more text. The screen shows them in the order they came.

### Block 3: errors keep the app open

```python
except Exception as error:  # a model or network error must not close the app
    await log.mount(Static(f"Error: {error}", classes="error", markup=False))
finally:
    ...
    prompt.disabled = False
```

- **Why:** "Ollama is not running" is a message, not a crash. The person starts Ollama and asks again.

### Block 4: a paused run resumes in the same loop (lesson 30)

```python
while request is not None:  # a paused run resumes in the same loop
    approval: Approval | None = None
    async for event in turn_events(self.agent, request, self.thread_id, seen):
        if isinstance(event, Approval):
            approval = event
            continue
        reply = await self.show(event, log, panels, reply)
    request = None if approval is None else await self.ask(approval)
```

- **What:** a turn can pause many times (a write, then a command). Each pause asks, then resumes
  with `Command(resume={"decisions": [...]})`.
- **`seen`:** one set for the whole turn, so the paused call is not shown twice after a resume.

### Block 5: "always" before the resume

```python
answer = await self.push_screen_wait(ApprovalScreen(action["name"], action["args"]))
if answer == "a":
    if self.policy is not None:
        self.policy.always_allow(action["name"], action["args"])
    if self.root is not None:
        save_always(self.root, action["name"], action["args"])
```

- **Why before:** the resumed run goes on to later calls, and they must see the new rule. Lesson 09
  had this bug.
- **`push_screen_wait`:** shows the modal and waits for its answer. It works only in a worker, and
  `run_turn` is one.

### Block 6: all tools, behind the policy

```python
tools = [*make_file_tools(root), make_shell_tool(root)]
...
middleware=permission_middleware(policy, tools),
```

- **What:** reads run; writes and commands ask; denied commands are refused before they run.

### Block 7: input routing (lesson 31)

```python
if text.startswith("/"):
    self.run_slash(text)
else:
    self.run_turn(text)
```

- **What:** a slash command never goes to the model. It runs in its own worker, so a slow
  `/compact` does not freeze the screen.

### Block 8: the agent is built at start

```python
async def on_mount(self) -> None:
    if self.agent is None and self.factory is not None:
        self.agent = self.factory(self.model_name, await open_saver(self.sessions_path))
```

- **Why:** the SQLite connection must open in the app's event loop. `factory` is kept, so `/model`
  can build a new agent on the same checkpointer.

### Block 9: project context and todos (lesson 32)

```python
system_prompt=SYSTEM + project_prompt(root),
# TodoListMiddleware (LangChain) adds the write_todos tool and a "todos" state key.
middleware=[TodoListMiddleware(), *permission_middleware(policy, tools)],
```

- **`project_prompt(root)`:** the project's `AGENTS.md`, read once at start.
- **`TodoListMiddleware`:** LangChain's own todo tool and prompt. We wrote no todo tool.

```python
if event.name == "write_todos":  # the plan: shown above the status line, too
    self.query_one("#todos", TodoList).show(event.args.get("todos", []))
```

- **What:** the plan is the call's arguments. The panel in the log keeps the history; the list
  above the status line shows the current plan.

### Block 10: extensions at start and on change (lesson 33)

```python
async def reload_extensions(self, rebuild: bool = False) -> None:
```

- **What:** load skills, plugins and MCP servers again, keep the browser, and (with `rebuild`)
  build a new agent on the same checkpointer and thread.

```python
hooks = [hook_middleware(ext.hooks, root)] if ext.hooks else []
...
middleware=[TodoListMiddleware(), *permission_middleware(policy, tools), *hooks],
```

- **Why hooks last:** a call that the policy denies never reaches a plugin's hook.

## Try it
1. Run `uv run agent ollama:qwen38-27b` in an empty folder. Ask it to create and run `hello.py`.
   Answer `n` to the write. Check: no file, and the agent asks what you want.
