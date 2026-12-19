"""PostToolUse hook: after a .py file is written or edited, format it with ruff, and say so.

Owns: running `ruff format` on the changed file.
Does not own: which tools trigger it (hooks.json).
"""

import json
import subprocess
import sys
from pathlib import Path

payload = json.load(sys.stdin)
path = Path(payload["tool_input"].get("path", ""))
if path.suffix != ".py" or not path.is_file():  # the hook runs in the project folder
    sys.exit(0)

before = path.read_text(encoding="utf-8")
subprocess.run([sys.executable, "-m", "ruff", "format", "--quiet", str(path)], check=False)
if path.read_text(encoding="utf-8") != before:
    # Exit 2 on a PostToolUse hook: the message is added to the tool result for the model.
    print(f"{path} was reformatted by ruff. Read it again before you edit it.", file=sys.stderr)
    sys.exit(2)
sys.exit(0)
