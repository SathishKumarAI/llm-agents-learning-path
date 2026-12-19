# `lessons/20_plugins/plugins/warranty-desk/.claude-plugin/plugin.json`

## What this file does
It is the plugin's manifest: its name, version and description.

## Why it exists
A folder is a plugin only if it has this file. The registry reads it first, and refuses a folder
without one.

## How to think about it
The manifest is the plugin's ID card. The name must match the folder name, so that "enable
warranty-desk" can only mean one folder.

## Block by block

### Block 1: the fields

```json
{
  "name": "warranty-desk",
  "version": "1.0.0",
  "description": "Warranty claims for Brightwater Bikes: a claim skill, a warranty MCP server, and a photo check."
}
```

- **Why the description lists the parts:** `review()` prints it first. A person reads it before they
  enable the plugin.
- **Why a version:** two people can say which version they run. A changed plugin gets a new version.

## Try it

1. Change `"name"` to `"warranty"`. Run `uv run pytest lessons/20_plugins`. Check: the load fails
   with "does not match the folder". Then change it back.
