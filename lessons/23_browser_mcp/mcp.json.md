# `lessons/23_browser_mcp/mcp.json`

## What this file does
It links two browser MCP servers: Playwright MCP and Chrome DevTools MCP, each with pinned versions
and safe flags.

## Why it exists
Both servers have defaults that are fine for a person at a desk and wrong for an agent: a visible
window, a saved profile, and (DevTools) usage data sent to Google.

## Block by block

### Block 1: Playwright MCP

```json
"args": [
  "-y",
  "@playwright/mcp@0.0.88",
  "--headless",
  "--isolated",
  "--allowed-origins",
  "${SITE_ORIGIN}"
]
```

- **`--isolated`:** the profile lives in memory. No cookies or logins survive the run.
- **`--allowed-origins`:** only the practice site. The server's own help says this "does not serve
  as a security boundary", so it is a filter for mistakes, not a guard against attacks.

### Block 2: Chrome DevTools MCP

```json
"args": [
  "-y",
  "chrome-devtools-mcp@1.17.0",
  "--headless",
  "--isolated",
  "--no-usage-statistics",
  "--no-performance-crux"
]
```

- **The two `--no-...` flags:** at start the server prints that Google collects usage statistics and
  that performance tools may send trace URLs to the CrUX API. These flags turn both off.
- **It uses your Chrome:** the installed Chrome stable, with a temporary profile (`--isolated`), not
  your own profile.

## Try it

1. Run `npx -y @playwright/mcp@0.0.88 --help` and read the `--allowed-origins` entry. Check: find
   the words "not ... a security boundary".
