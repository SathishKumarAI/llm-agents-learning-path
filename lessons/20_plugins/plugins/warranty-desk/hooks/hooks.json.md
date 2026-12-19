# `lessons/20_plugins/plugins/warranty-desk/hooks/hooks.json`

## What this file does
It runs `require_photo.py` before every call of `warranty_file_claim`.

## Why it exists
The rule "a claim needs a photo" is in the skill. A skill can be ignored by a model. A hook cannot.

## Block by block

### Block 1: the match

```json
"matcher": "warranty_file_claim",
```

- **What:** the full tool name, with the server prefix. Other tools never run this hook.

### Block 2: the command

```json
{ "type": "command", "command": "\"${PYTHON}\" \"${CLAUDE_PLUGIN_ROOT}/hooks/require_photo.py\"" }
```

- **Why quotes:** the install path can contain spaces.

## Try it

1. Change the matcher to `""`. Check: `warranty_years` is now blocked too. It has no `photo`
   argument, so the hook sees an empty photo. A matcher that is too wide breaks good calls.
