# `lessons/20_plugins/plugins/warranty-desk/hooks/require_photo.py`

## What this file does
A `PreToolUse` hook. It blocks a warranty claim whose `photo` is empty or a word like "none".

## Why it exists
It enforces a business rule in code: no claim without a photo, whatever the model decides.

## Block by block

### Block 1: the rule

```python
args = json.load(sys.stdin)["tool_input"]
photo = str(args.get("photo", "")).strip()
if not photo or photo.lower() in {"none", "n/a", "no photo", "-"}:
    print("A warranty claim needs a photo of the part. Ask the customer for one.", file=sys.stderr)
    sys.exit(2)
sys.exit(0)
```

- **Why the list of words:** a model asked to "file it anyway" often fills a required field with
  "none". An empty check alone would let that through.
- **Why the message says what to do:** "Ask the customer for one" is the next step for the model.

## Try it

1. Run it by hand: `echo '{"tool_input": {"photo": "n/a"}}' | uv run python lessons/20_plugins/plugins/warranty-desk/hooks/require_photo.py; echo $?`.
   Check: exit code 2.
