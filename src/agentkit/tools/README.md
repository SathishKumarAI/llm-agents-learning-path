# agentkit/tools

Tools that agents can call. One tool family per file. Import each tool from its own module.

## Change to file

| Change | File |
|---|---|
| Arithmetic, the safe expression check | `calculator.py` |
| Read, write, edit, list, search files; the project-folder guard | `files.py` |
| Run a shell command; timeout; output limit | `shell.py` |
| Read-only SQL; the schema tool | `sql.py` |
| Web search, fetch a page, the URL (SSRF) guard | `web.py` |
| A real browser: snapshot, click and type by ref, request guard | `browser.py` |
| Limits (lines, characters, rows, seconds) | `../config.py` |
| Which calls need a person | `../permissions.py` |

## Rules for a new tool

| Rule | Why |
|---|---|
| Treat each argument as untrusted text | The model can be steered by a file or a web page |
| Use an allow list, not a deny list, for what the tool can do | A deny list always misses one case |
| Cap the size of each result | One huge result fills the model's context |
| Raise an error with a message that says what to do next | `ToolErrorMiddleware` sends it to the model |
| Show only relative paths and names in errors | A full path shows the user name and the folder layout |
| Add the tool to `permissions.py` if it changes anything | Unknown tools ask by default, but say so on purpose |

## Added by lesson

| Lesson | File |
|---|---|
| 07 | `calculator.py` (written in lesson 06) |
| 08 | `files.py`, `shell.py` |
| 11 | `sql.py` |
| 21 | `web.py` |
| 22 | `browser.py` |
| 36 | `browser.py`: `risky()`, `screenshot()`, `viewport`, the `actions` count |
