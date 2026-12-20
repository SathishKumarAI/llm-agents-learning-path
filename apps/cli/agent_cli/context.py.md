# `apps/cli/agent_cli/context.py`

## What this file does
`project_prompt(root)` reads the project's `AGENTS.md`, cuts it at
`config.PROJECT_PROMPT_MAX_CHARS`, and returns it in `<project_instructions>` tags for the end of
the system prompt. With no file, it returns `""`.

## Why it exists
Each project has its own rules: the test command, the style, what not to touch. The person writes
them once in `AGENTS.md`, and the agent follows them in every session. Claude Code reads
`CLAUDE.md` for the same reason; `AGENTS.md` is the name that many coding agents share.

## How to think about it
`AGENTS.md` is an instruction from the project, so it goes in the system prompt, not in a tool
result. That is also its risk: a cloned repo can hold an `AGENTS.md` that you did not write. Read it
before you run the agent in someone else's project. The approval prompt (lesson 30) still guards
every write and command.

## Block by block

```python
limit = config.PROJECT_PROMPT_MAX_CHARS
if len(text) > limit:
    text = text[:limit] + f"\n... ({config.PROJECT_PROMPT_FILE} cut at {limit} characters)"
```

- **Why a cap:** a 2 MB file would fill the context on every call. The note tells the model that it
  did not see all of it.

```python
f"\n\nThe project's instructions, from {config.PROJECT_PROMPT_FILE}. Follow them unless "
f"the person says otherwise:\n<project_instructions>\n{text}\n</project_instructions>"
```

- **Why tags:** they mark where the file starts and ends, so the model does not mix it with the
  base prompt.
- **"unless the person says otherwise":** the person in the session wins over a file.

## Try it
1. Write `AGENTS.md` with "Answer in French." Start `uv run agent` in that folder and say hello.
