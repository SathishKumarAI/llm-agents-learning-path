# `apps/cli`: the terminal agent

A coding agent in your terminal, like Claude Code, built on `agentkit`. Start it in a project folder:

```bash
uv run agent                      # the model from LLM_MODEL
uv run agent ollama:qwen38-27b
```

## Change -> file

See [`agent_cli/README.md`](agent_cli/README.md).

## Lessons that build it

| Lesson | Adds |
|---|---|
| 29 | The REPL: input, streamed Markdown, a panel for each tool call |
| 30 | Write and shell tools, the approval modal, "always" saved to `.agent/settings.json` |
| 31 | Slash commands; conversations saved in `.agent/memory.sqlite` |
| 32 | `AGENTS.md` in the prompt, a todo list, plan mode (`/plan`) |
| 33 | `/skills`, `/plugin`, `/mcp`, `/browser` |
