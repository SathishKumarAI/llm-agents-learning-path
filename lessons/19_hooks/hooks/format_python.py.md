# `lessons/19_hooks/hooks/format_python.py`

## What this file does
A `PostToolUse` hook. After a `.py` file is written or edited, it runs `ruff format` on it. If the
file changed, it exits 2 with a message, so the model knows.

## Why it exists
Models write code in many styles. A formatter after each write keeps the project in one style with
no effort from the model. Many Claude Code users have this exact hook.

## How to think about it
A formatter changes the file under the model's feet. If the model later edits the file with an
`old` text from its memory, `edit_file` fails ("text not found"). So the hook tells the model:
"read it again before you edit it".

## Block by block

### Block 1: only Python files that exist

```python
if path.suffix != ".py" or not path.is_file():  # the hook runs in the project folder
    sys.exit(0)
```

- **What:** do nothing for other files, or for a write that did not happen.

### Block 2: tell the model only when it matters

```python
before = path.read_text(encoding="utf-8")
subprocess.run([sys.executable, "-m", "ruff", "format", "--quiet", str(path)], check=False)
if path.read_text(encoding="utf-8") != before:
    # Exit 2 on a PostToolUse hook: the message is added to the tool result for the model.
    print(f"{path} was reformatted by ruff. Read it again before you edit it.", file=sys.stderr)
    sys.exit(2)
```

- **Why compare before and after:** a message for every write would be noise. The model is told
  only when its view of the file is now wrong.
- **Why `sys.executable -m ruff`:** the same Python that runs the hook has `ruff` installed.

## Try it

1. Write a file `x.py` with `x=1` and run the hook on it by hand. Check: the file is `x = 1` and the
   exit code is 2.
