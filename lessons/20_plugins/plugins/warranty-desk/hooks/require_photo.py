"""PreToolUse hook of the warranty-desk plugin: a claim with no photo is blocked.

Owns: the photo rule.
Does not own: when it runs (hooks.json: only for warranty_file_claim).
"""

import json
import sys

args = json.load(sys.stdin)["tool_input"]
photo = str(args.get("photo", "")).strip()
if not photo or photo.lower() in {"none", "n/a", "no photo", "-"}:
    print("A warranty claim needs a photo of the part. Ask the customer for one.", file=sys.stderr)
    sys.exit(2)
sys.exit(0)
