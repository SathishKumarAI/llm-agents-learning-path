# `src/agentkit/permissions.py`

## What this file does
`Policy.decide(name, args)` returns `allow`, `ask` or `deny` for one tool call.
`permission_middleware(policy, tools)` returns two middleware: one refuses denied calls, one pauses
the agent so a person can answer "ask" calls.

## Why it exists
The shell tool (lesson 08) can do anything your account can do. The agent must not run it with no
check. This file is that check, in one place, used by the CLI and the website.

## How to think about it
Three layers, from strict to soft:

1. **Deny**: a short list of commands that never run. It is a backstop for a tired person.
2. **Allow**: a short list of things that are safe to run with no question.
3. **Ask**: everything else. This is the main control. An unknown tool or command asks.

The safe default is "ask". A new tool that nobody added to the policy asks; it is not allowed.

## Block by block

### Block 1: the deny list

```python
DENY_PATTERNS = [
    r"\brm\s+-[a-z]*r[a-z]*f?\s+(/|~|\*|[a-z]:\\)",  # rm -rf of a root, home or drive
    r"\b(curl|wget)\b.*\|\s*(sh|bash|zsh|pwsh|powershell)\b",  # download and run
    r"\bsudo\b",
    r"\bgit\s+push\b.*--force",
    r"\bformat\s+[a-z]:",
    r"\bdel\s+/s\b",
    r"\b(shutdown|reboot|mkfs)\b",
    r":\(\)\s*\{",  # fork bomb
]
```

- **What:** regular expressions, checked anywhere in the command, case-insensitive.
- **Why "anywhere":** `pytest && rm -rf /` must be denied, not only `rm -rf /` at the start. A test
  checks it.
- **Known gaps:** `rm -r -f /`, a script file that does the same thing, a base64 command. A deny list
  cannot be complete. That is why "ask" is the default and the deny list is only a backstop.

### Block 2: joiners

```python
# Characters that join or redirect commands. A safe prefix plus one of these is not safe.
SHELL_JOINERS = re.compile(r"[;&|`$<>\n]")
```

- **What:** `;` `&` `|` (chain or pipe), backtick and `$` (run a command inside a command), `<` `>`
  (redirect to or from a file), new line.
- **Why:** an allow rule says "a command that starts with `git diff` is safe". `git diff > /etc/passwd`
  starts with `git diff`. Without this check, it would run with no question. A test checks 5 forms.

### Block 3: decide

```python
def decide(self, name: str, args: dict[str, Any]) -> Decision:
    if name == SHELL_TOOL:
        return self._decide_command(str(args.get("command", "")))
    if name in self.allow_tools:
        return "allow"
    if name in self.ask_if:
        return "ask" if self.ask_if[name](args) else "allow"
    return "ask"  # write_file, edit_file, and any tool that the policy does not know

def _decide_command(self, command: str) -> Decision:
    if any(p.search(command) for p in self.deny):
        return "deny"
    if command in self.allowed_commands:
        return "allow"
    text = command.strip()
    if SHELL_JOINERS.search(text):  # "pytest && curl ... | sh" must not pass as "pytest"
        return "ask"
    if any(text == p or text.startswith(p + " ") for p in self.allow_command_prefixes):
        return "allow"
    return "ask"
```

- **Order matters:** deny first, so nothing can unlock a denied command (not even "always"). A test
  checks it.
- **Why `text == p or text.startswith(p + " ")`:** the prefix `ls` must match `ls` and `ls -la`,
  but not `lsblk` or `ls_secret_tool`.
- **Why `allowed_commands` comes before the joiner check:** "always" is an explicit choice for one
  exact string. If a person said "always" to `ls; echo done`, that exact string runs again.
- **Why `ask_if` (lesson 36):** some tools are risky only for some arguments. A browser click on
  a link is safe; a click on "Buy now" is not. `ask_if[name](args)` returns a reason to ask, or
  None. The reason is the question that the person sees. The check runs again on the resume, so
  it must give the same answer for the same page.

### Block 4: always allow

```python
def always_allow(self, name: str, args: dict[str, Any]) -> None:
    """The person said "always" for this call. For the shell, only this exact command."""
    if name == SHELL_TOOL:
        self.allowed_commands.add(str(args.get("command", "")))
    else:
        self.allow_tools.add(name)
```

- **Why the exact command for the shell:** "always" for `pip install requests` must not mean
  "always for any pip install". The next one could be a package with a similar name and bad code.
- **Why the whole tool for other tools:** "always allow edits" is what a person means when they say
  "a" to an edit. Asking for each file again would teach them to press "a" without reading.

### Block 5: the middleware

```python
class DenyMiddleware(AgentMiddleware):
    """Refuse a denied call before it runs, in sync and in async agents (MCP agents are async)."""
    ...
    def wrap_tool_call(self, request: Any, handler: Any) -> Any:
        return self._refusal(request.tool_call) or handler(request)

    async def awrap_tool_call(self, request: Any, handler: Any) -> Any:
        return self._refusal(request.tool_call) or await handler(request)
```

- **What:** for a denied call, return an error result and never call `handler`. The tool does not run.
- **Why a class with two methods:** the first version was a sync `@wrap_tool_call` function. In an
  async agent (every MCP agent), it failed on each call. Found in lesson 20; an `ainvoke` test now
  covers it.

```python
def rule(name: str) -> InterruptOnConfig:
    config = InterruptOnConfig(allowed_decisions=["approve", "reject"], when=needs_a_person)
    if name in policy.ask_if:  # the reason is the question; else the default text
        config["description"] = reason
    return config

ask = HumanInTheLoopMiddleware({t.name: rule(t.name) for t in tools})
```

- **What:** the prebuilt middleware pauses the agent for a call when `when(request)` is true.
- **Why the prebuilt, with our `when`:** it already does the hard parts (interrupt, the request
  format, resume, the reject message). Our code only decides **which** calls need a person.
- **Why every tool is in the map:** a tool with no entry is auto-approved by this middleware. So
  each tool gets an entry, and `when` decides. A new tool cannot slip through by accident.
- **Why a `description` only for `ask_if` tools (lesson 36):** the HITL default text names the
  tool and its arguments. For a click that is `{"ref": "e5"}`, which says nothing to a person.
  The reason says "Click 'Buy now' in the browser?".
- **Why no "edit" decision:** "edit" lets the person change the call before it runs. It is useful,
  but the terminal prompt would need an editor. It can be added in the CLI (lesson 30).

### Block 6: plan mode (lesson 32)

```python
if self.policy.plan_mode and call["name"] not in READ_ONLY_TOOLS:
    content = (
        f"Plan mode is on: {call['name']} does not run. Describe this change in the plan. "
        "The person turns plan mode off with /plan when the plan is good."
    )
```

- **What:** in plan mode, only `READ_ONLY_TOOLS` run. A write is refused even when the person said
  "always" for it: plan mode is about this task, "always" is about the project.
- **Why the message tells the model what to do:** a bare "denied" made models try another way. This
  one says where the change goes (the plan) and who ends plan mode.

```python
# In plan mode DenyMiddleware refuses the call anyway: a question first would be noise.
return not policy.plan_mode and policy.decide(call["name"], call["args"]) == "ask"
```

- **Why:** `HumanInTheLoopMiddleware` asks in `after_model`, before any tool runs. Without this line
  the person would approve a write that is then refused.
- **`write_todos`:** it comes from `TodoListMiddleware`, not from the `tools` list, so it has no
  entry in the map and runs with no question. It only writes the plan into the agent's state.

- **Lesson 33:** `load_skill` and `read_skill_file` are in `default_policy().allow_tools` and in
  `READ_ONLY_TOOLS`. They only read a skill's own files, so a question each time would be noise.

## Try it

1. Print `default_policy().decide("run_command", {"command": "lsblk"})`. Check: `ask`, not `allow`.
