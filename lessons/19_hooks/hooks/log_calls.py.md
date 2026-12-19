# `lessons/19_hooks/hooks/log_calls.py`

## What this file does
A `PostToolUse` hook for every tool. It appends one JSON line for each call (time, tool, input,
the first 200 characters of the result) to `.agent/tool-log.jsonl` in the project.

## Why it exists
After an agent run, you want to know what it did. A log line for each call is the record.

## How to think about it
JSON Lines (one JSON object on each line) is easy to append to, easy to read with any tool, and a
half-written last line does not break the lines before it.

## Block by block

### Block 1: the line

```python
line = {
    "time": time.strftime("%Y-%m-%dT%H:%M:%S"),
    "tool": payload["tool_name"],
    "input": payload["tool_input"],
    "result": payload["tool_response"][:200],  # a short preview, not the whole file
}
```

- **Why only 200 characters:** a `read_file` result can be a whole file. The log needs to show what
  happened, not copy the project.
- **Limit:** `input` is logged in full. A `write_file` input contains the file text. For a project
  with secrets in files, log only the path.

## What can go wrong

| Problem | Cause | Fix |
|---|---|---|
| A blocked call is missing from the log | `PostToolUse` runs only after a call that ran | Also log from a `PreToolUse` hook |

## Try it

1. Run the lesson, then `cat .agent/tool-log.jsonl` in the temp folder it printed. Check: one line
   for each tool that ran.
