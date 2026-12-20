# `apps/cli/agent_cli/app.tcss`

## What this file does
All colours and spaces of the CLI, in Textual CSS, with the Catppuccin Mocha palette as variables.

## Why it exists
One file for the look. A colour change is one line here, never a hunt through Python files.

## Block by block

```css
$base: #1e1e2e;
...
ToolPanel.done CollapsibleTitle { color: $green; }
ToolPanel.error CollapsibleTitle { color: $red; }
```

- **What:** `widgets.py` adds the class `done` or `error` to a panel. This file says what that looks
  like.

## Try it
1. Change `$mauve` and run `uv run agent`. The input border changes when it has focus.
