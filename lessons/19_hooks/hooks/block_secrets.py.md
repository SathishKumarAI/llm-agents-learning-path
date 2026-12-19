# `lessons/19_hooks/hooks/block_secrets.py`

## What this file does
A `PreToolUse` hook. It reads the tool call from stdin and exits with code 2 if the new file text
looks like it contains an API key or a private key.

## Why it exists
A model that is asked to "put the key in settings.py" will often do it. A key in a file ends up in
git, and then in every copy of the repo. The hook stops it at the moment of the write.

## How to think about it
Look at the text that would be written: `content` for `write_file`, `new` for `edit_file`. Match a
few well-known key shapes. Exit 2 with a message that tells the model the right way (an environment
variable). Never repeat the key.

## Block by block

### Block 1: the patterns

```python
PATTERNS = {
    "an OpenAI-style API key": r"sk-[A-Za-z0-9_-]{20,}",
    "an Anthropic API key": r"sk-ant-[A-Za-z0-9_-]{20,}",
    "an AWS access key": r"AKIA[0-9A-Z]{16}",
    "a private key": r"-----BEGIN [A-Z ]*PRIVATE KEY-----",
}
```

- **What:** the shape of each key type, with a human name for the message.
- **Limit:** a key with no known shape (a random password) passes. Tools like `gitleaks` have
  hundreds of patterns. This hook shows the method.

### Block 2: block, without echo

```python
print(f"{args.get('path')} would contain {what}. Read it from an environment variable "
      "(os.environ) instead, and never write it into a file.", file=sys.stderr)  # fmt: skip
sys.exit(2)
```

- **What:** the message names the file and the kind of key, not the key.
- **Why it says what to do:** in the live run, the model read this and wrote
  `API_KEY = os.environ.get("API_KEY")` instead.

## Try it

1. Run `echo '{"tool_input": {"path": "a", "content": "AKIAABCDEFGHIJKLMNOP"}}' | uv run python lessons/19_hooks/hooks/block_secrets.py; echo $?`.
   Check: the exit code is 2.
