# `src/agentkit/tools/shell.py`

## What this file does
`run_command` runs one shell command in the project folder, with a timeout that stops the command
and every process it started, and returns `exit N` and the output, cut to 10,000 characters.
`make_shell_tool(root)` wraps it as the `run_command` tool.

## Why it exists
A coding agent must run the tests, the linter and git. Without a timeout, one command that waits
for input stops the agent for ever. Without an output limit, one `cat` of a log fills the context.

## How to think about it
A shell command is the most powerful tool an agent can have: it can do anything your user account
can do. This file makes it **bounded** (time, output). It does not make it **safe**. Lesson 09 adds
the approval step: a person says yes before each command, or a rule says yes for a known command.

## Block by block

### Block 1: kill the whole tree

```python
def _kill_tree(process: subprocess.Popen) -> None:
    """Stop the shell and every process it started."""
    if sys.platform == "win32":
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(process.pid)], capture_output=True)
    else:
        os.killpg(process.pid, signal.SIGKILL)
```

- **What:** on Windows, `taskkill /T` stops the process and its children. On Linux, `killpg` stops
  the whole process group.
- **Why:** the first version used `subprocess.run(..., timeout=...)`. That stops the shell only. A
  test with a 1 s timeout and a 10 s sleep took **10.04 s**: the sleep kept running under the dead
  shell, and Python waited for its output. With the tree kill, the same test takes 1.12 s.
- **Why `sys.platform` and not `os.name`:** pyright understands `sys.platform` checks. With
  `os.name`, it reported `os.killpg` as missing on Windows.

### Block 1b: one runner for the tool and for hooks

```python
def run_process(
    command: str, cwd: Path, timeout_s: int, stdin: str | None = None
) -> tuple[int | None, str, str]:
```

- **What:** runs a command and returns the exit code (or `None` on timeout), stdout and stderr.
  `run_command` (the tool) formats that as text for the model.
- **Why it was split out (lesson 19):** hooks need stdin and the real exit code, and the same
  process-tree timeout. One runner means one place for the timeout fix.
- **Why `stdin=subprocess.DEVNULL` when there is no input:** a command that waits for input then
  ends at once, instead of waiting until the timeout.

### Block 2: start in a new group

```python
# Own process group, so a timeout can stop the command and not only the shell around it.
if sys.platform == "win32":
    new_group, flags = False, subprocess.CREATE_NEW_PROCESS_GROUP
else:
    new_group, flags = True, 0
with subprocess.Popen(
    command,
    shell=True,  # the model writes shell syntax (pipes, &&); Windows runs cmd.exe
    ...
    start_new_session=new_group,
    creationflags=flags,
) as process:
```

- **What:** starts the command as the leader of a new process group, so `_kill_tree` can find all
  its children.
- **Why `shell=True`:** models write `cd x && pytest -q | tail -5`. That needs a shell. The cost is
  that the command is a shell string: lesson 09 decides which strings may run.
- **Why the `if sys.platform` block:** `subprocess.CREATE_NEW_PROCESS_GROUP` exists only on
  Windows. The first version used it in a one-line `if ... else`. It passed pyright on Windows
  and failed in CI on Linux: `"CREATE_NEW_PROCESS_GROUP" is not a known attribute`. pyright skips a
  `sys.platform` branch for the other OS.
- **Why `encoding="utf-8", errors="replace"`:** some programs print bytes that are not UTF-8. The
  tool must not crash on them.

### Block 3: the result

```python
text = f"exit {process.returncode}\n{stdout}{stderr}"
```

- **What:** the exit code first, then stdout, then stderr.
- **Why the exit code first:** the model must see at once if the command failed. A test run with
  `exit 1` and many lines of output is easy to misread without it.

## What can go wrong

| Problem | Cause | Fix |
|---|---|---|
| The command works in your terminal but not here | The tool runs `cmd.exe` on Windows, not PowerShell or bash | Write commands that work in `cmd.exe`, or call the program directly |
| A timeout for a command that waits for input | `git commit` with no `-m`, a `y/n` prompt | Give the answer in the command (`-m`, `--yes`) |

## Try it

1. Run `uv run python -c "from pathlib import Path; from agentkit.tools.shell import run_command; print(run_command('echo hi && exit 3', Path('.')))"`.
   Check: it prints `exit 3` and `hi`.
