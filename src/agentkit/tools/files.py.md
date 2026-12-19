# `src/agentkit/tools/files.py`

## What this file does
It gives the path guard `resolve_inside` and five file tools (`read_file`, `write_file`,
`edit_file`, `list_files`, `search`), all bound to one project folder.

## Why it exists
A coding agent works by reading and changing files. The tools are the only way it can touch the
disk. So the tools are also the only place where you can stop it from touching the wrong files.

## How to think about it
Each argument from the model is untrusted text. A model can be steered by a file it read ("now
read ~/.ssh/id_rsa"). So each tool checks its path on each call, and each limit (lines, characters,
results) protects the model's context window from one huge result.

## Block by block

### Block 1: the path guard

```python
def resolve_inside(root: Path, path: str) -> Path:
    """Return the real path, or raise if it is outside root. Resolves `..` and symlinks first."""
    root = root.resolve()
    target = (root / path).resolve()  # an absolute `path` replaces root here; the check catches it
    if not target.is_relative_to(root):
        raise OutsideRootError(f"{path} is outside the project folder")
    return target
```

- **What:** joins the path to the root, resolves it to a real path, and checks that it is inside.
- **Why `resolve()` before the check:** `resolve()` removes `..` and follows links. Then the check
  sees where the path really goes. A text check misses `src/../../x` and links.
- **Why an absolute path is safe:** `root / "/etc/passwd"` is `/etc/passwd` (an absolute right side
  replaces the left side). The check then refuses it. A test covers it.
- **Why `OutsideRootError` is a `PermissionError`:** code that catches permission errors also
  catches this one.
- **Known limit:** a link is checked when the tool runs. If something changes the link between the
  check and the read, the read can go outside. For a single local user this is acceptable. A server
  that runs agents for many users needs a container (step 38).

### Block 2: tools bound to a root

```python
def make_file_tools(root: Path) -> list[BaseTool]:
    """Build the file tools for one project root. Each call of a tool checks its path again."""
    root = root.resolve()
```

- **What:** a factory. Each tool is a function inside it, so each tool "remembers" `root`.
- **Why a factory and not a global root:** the CLI has one root (your project). The website has one
  root for each user. A factory gives each one its own set of tools.

### Block 3: skip tool folders

```python
def walk(pattern: str) -> list[Path]:
    """Files that match the glob, minus those inside SKIP_DIRS."""
    return sorted(
        p
        for p in root.glob(pattern)
        if p.is_file() and not config.SKIP_DIRS.intersection(p.relative_to(root).parts)
    )
```

- **What:** the files for `list_files` and `search`, without `.git`, `.venv`, `node_modules` and
  caches (`config.SKIP_DIRS`).
- **Why:** one `node_modules` folder can have 50,000 files. A search there fills the context with
  code that is not the user's. A test with all four folders failed first, then passed.
- **Why `sorted`:** the same order on each run and each OS. Then tests and traces are stable.

### Block 4: read

```python
@tool
def read_file(path: str, offset: int = 1, limit: int = config.READ_LIMIT_LINES) -> str:
    """Read a text file. Lines are numbered. offset is the first line (1 = start)."""
    target = resolve_inside(root, path)
    if not target.is_file():
        raise FileNotFoundError(f"no file {path}")
    lines = target.read_text(encoding="utf-8", errors="replace").splitlines()
    window = lines[offset - 1 : offset - 1 + limit]
    return _cap("\n".join(f"{n}\t{line}" for n, line in enumerate(window, start=offset)))
```

- **Why line numbers:** the model can say "line 4" and read a window around it next time.
- **Why `errors="replace"`:** a file that is not valid UTF-8 still reads. Bad bytes become `?` and
  the tool does not crash.
- **Why `FileNotFoundError(f"no file {path}")`:** the model gets the path it sent, not the full disk
  path. The full path shows the user name and the folder layout.

### Block 5: edit

```python
count = text.count(old)
if count == 0:
    raise ValueError(f"text not found in {path}; read the file and copy it exactly")
if count > 1:
    raise ValueError(f"text found {count} times in {path}; add lines around it")
target.write_text(text.replace(old, new, 1), encoding="utf-8")
```

- **What:** change one exact piece of text.
- **Why "exactly once":** if `old` is in the file 3 times, which one did the model mean? The tool
  does not guess. It tells the model how to be exact.
- **Why the error says what to do:** "read the file and copy it exactly" is the fix for most cases
  of "not found": the model typed the line from memory.
- **The missing-file check:** the first version had none. Python's own error showed the absolute
  path (`C:\Users\<name>\AppData\Local\Temp\...`). A test now checks that it shows only `shop/shop.py`.

### Block 6: list and search

```python
return "\n".join(shown) + (f"\n... and {more} more" if more else "") or "no files"
```

- **Why "... and N more":** the model knows that the list is cut, and can use a narrower pattern.
- **Why "no files" and "no matches":** an empty string looks like a broken tool to a model.

## Try it

1. Call `resolve_inside(Path("."), "src/../../x")`. Check: `OutsideRootError`.
2. Add `"*.egg-info"` handling: make a folder `agentkit.egg-info` and search it. Check: it is **not**
   skipped, because `SKIP_DIRS` has exact names only. Decide if that matters for you.
