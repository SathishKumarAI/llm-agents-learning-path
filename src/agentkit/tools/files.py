"""File tools for a coding agent: read, write, edit, list, search. All stay inside one root folder.

Owns: the path guard (resolve_inside) and the five file tools.
Does not own: the shell tool (tools/shell.py) or approval before a write (lesson 09).
"""

import re
from pathlib import Path

from langchain_core.tools import BaseTool, tool

from agentkit import config


class OutsideRootError(PermissionError):
    """The path resolves to a place outside the project root."""


def resolve_inside(root: Path, path: str) -> Path:
    """Return the real path, or raise if it is outside root. Resolves `..` and symlinks first."""
    root = root.resolve()
    target = (root / path).resolve()  # an absolute `path` replaces root here; the check catches it
    if not target.is_relative_to(root):
        raise OutsideRootError(f"{path} is outside the project folder")
    return target


def _cap(text: str) -> str:
    limit = config.MAX_TOOL_OUTPUT_CHARS
    return text if len(text) <= limit else text[:limit] + f"\n... cut at {limit} characters"


def make_file_tools(root: Path) -> list[BaseTool]:
    """Build the file tools for one project root. Each call of a tool checks its path again."""
    root = root.resolve()

    def rel(p: Path) -> str:
        return p.relative_to(root).as_posix()

    def walk(pattern: str) -> list[Path]:
        """Files that match the glob, minus those inside SKIP_DIRS."""
        return sorted(
            p
            for p in root.glob(pattern)
            if p.is_file() and not config.SKIP_DIRS.intersection(p.relative_to(root).parts)
        )

    @tool
    def read_file(path: str, offset: int = 1, limit: int = config.READ_LIMIT_LINES) -> str:
        """Read a text file. Lines are numbered. offset is the first line (1 = start)."""
        target = resolve_inside(root, path)
        if not target.is_file():
            raise FileNotFoundError(f"no file {path}")
        lines = target.read_text(encoding="utf-8", errors="replace").splitlines()
        window = lines[offset - 1 : offset - 1 + limit]
        return _cap("\n".join(f"{n}\t{line}" for n, line in enumerate(window, start=offset)))

    @tool
    def write_file(path: str, content: str) -> str:
        """Create or replace a whole file. To change part of a file, use edit_file."""
        target = resolve_inside(root, path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
        return f"wrote {len(content)} characters to {rel(target)}"

    @tool
    def edit_file(path: str, old: str, new: str) -> str:
        """Replace the exact text `old` with `new`. `old` must occur exactly once in the file."""
        target = resolve_inside(root, path)
        if not target.is_file():
            raise FileNotFoundError(f"no file {path}")
        text = target.read_text(encoding="utf-8")
        count = text.count(old)
        if count == 0:
            raise ValueError(f"text not found in {path}; read the file and copy it exactly")
        if count > 1:
            raise ValueError(f"text found {count} times in {path}; add lines around it")
        target.write_text(text.replace(old, new, 1), encoding="utf-8")
        return f"edited {rel(target)}"

    @tool
    def list_files(pattern: str = "**/*") -> str:
        """List files that match a glob pattern, like "**/*.py". Paths use forward slashes."""
        found = [rel(p) for p in walk(pattern)]
        shown = found[: config.MAX_SEARCH_RESULTS]
        more = len(found) - len(shown)
        return "\n".join(shown) + (f"\n... and {more} more" if more else "") or "no files"

    @tool
    def search(pattern: str, glob: str = "**/*") -> str:
        """Find lines that match a regular expression. Returns path:line: text."""
        regex = re.compile(pattern)
        hits: list[str] = []
        for p in walk(glob):
            text = p.read_text(encoding="utf-8", errors="replace")
            for n, line in enumerate(text.splitlines(), start=1):
                if regex.search(line):
                    hits.append(f"{rel(p)}:{n}: {line.strip()}")
                    if len(hits) >= config.MAX_SEARCH_RESULTS:
                        return _cap("\n".join(hits) + "\n... more matches not shown")
        return _cap("\n".join(hits)) or "no matches"

    return [read_file, write_file, edit_file, list_files, search]
