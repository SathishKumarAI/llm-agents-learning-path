"""PostToolUse hook: append each tool call to .agent/tool-log.jsonl in the project folder.

Owns: the log line format.
Does not own: which tools are logged (hooks.json: every tool).
"""

import json
import sys
import time
from pathlib import Path

payload = json.load(sys.stdin)
log = Path(".agent") / "tool-log.jsonl"
log.parent.mkdir(exist_ok=True)
line = {
    "time": time.strftime("%Y-%m-%dT%H:%M:%S"),
    "tool": payload["tool_name"],
    "input": payload["tool_input"],
    "result": payload["tool_response"][:200],  # a short preview, not the whole file
}
with log.open("a", encoding="utf-8") as f:
    f.write(json.dumps(line) + "\n")
sys.exit(0)
