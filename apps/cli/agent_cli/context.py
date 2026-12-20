"""Project context: the project's own instructions (AGENTS.md) for the agent's system prompt.

Owns: project_prompt(), which reads the file, caps its size and says where it came from.
Does not own: the base system prompt (app.py) or where the file is named (config).
"""

from pathlib import Path

from agentkit import config


def project_prompt(root: Path) -> str:
    """The text to add to the system prompt, or "" when the project has no AGENTS.md."""
    path = root / config.PROJECT_PROMPT_FILE
    if not path.is_file():
        return ""
    text = path.read_text(encoding="utf-8", errors="replace")
    limit = config.PROJECT_PROMPT_MAX_CHARS
    if len(text) > limit:
        text = text[:limit] + f"\n... ({config.PROJECT_PROMPT_FILE} cut at {limit} characters)"
    return (
        f"\n\nThe project's instructions, from {config.PROJECT_PROMPT_FILE}. Follow them unless "
        f"the person says otherwise:\n<project_instructions>\n{text}\n</project_instructions>"
    )
