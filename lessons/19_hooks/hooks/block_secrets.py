"""PreToolUse hook: block a file write that contains something that looks like a secret.

Owns: the secret patterns and the block decision (exit 2, reason on stderr).
Does not own: when it runs (hooks.json) or how a block reaches the model (agentkit.hooks).
"""

import json
import re
import sys

PATTERNS = {
    "an OpenAI-style API key": r"sk-[A-Za-z0-9_-]{20,}",
    "an Anthropic API key": r"sk-ant-[A-Za-z0-9_-]{20,}",
    "an AWS access key": r"AKIA[0-9A-Z]{16}",
    "a private key": r"-----BEGIN [A-Z ]*PRIVATE KEY-----",
}

payload = json.load(sys.stdin)
args = payload["tool_input"]
text = str(args.get("content", "")) + str(args.get("new", ""))
for what, pattern in PATTERNS.items():
    if re.search(pattern, text):
        # Never print the secret itself: this text goes to the model and into logs.
        print(f"{args.get('path')} would contain {what}. Read it from an environment variable "
              "(os.environ) instead, and never write it into a file.", file=sys.stderr)  # fmt: skip
        sys.exit(2)
sys.exit(0)
