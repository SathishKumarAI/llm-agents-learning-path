# `tests/test_mcp_config.py`

## What this file does
It tests `load_mcp_config`: a `stdio` entry, an HTTP entry (with and without `type`), variables,
a missing variable, a default, and two bad entries.

## Why it exists
A config loader turns text into commands that run on your machine. Each rule must be exact, and a
missing secret must fail loudly without printing anything secret.

## Block by block

### Block 1: a stdio entry

```python
assert load_mcp_config(path) == {
    "shop": {
        "transport": "stdio",
        "command": "uv",
        "args": ["run", "python", "s.py"],
        "env": {},
        "cwd": str(tmp_path),
    }
}
```

- **What:** the exact connection, including `cwd`: the folder of the config file.

### Block 2: a missing variable

```python
entry = {"command": "x", "env": {"KEY": "${SECRET_KEY}"}}
with pytest.raises(KeyError, match="SECRET_KEY.*server 'gh'"):
    load_mcp_config(write(tmp_path, {"gh": entry}), env={})
```

- **What:** the error names the variable and the server.
- **Why `env={}`:** the test must not depend on your shell. With `os.environ`, a machine that has
  `SECRET_KEY` set would pass for the wrong reason.

## Try it

1. Add a test: a variable inside a list inside a dict (`{"env": {"A": ["${X}"]}}`). Check: it is
   expanded.
