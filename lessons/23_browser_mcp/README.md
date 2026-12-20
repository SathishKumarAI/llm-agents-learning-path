# Lesson 23: the browser through MCP

## Goal

At the end of this lesson, you can:

1. Give an agent a browser through an MCP server: Playwright MCP and Chrome DevTools MCP.
2. Compare them with our own browser tools on one task, by time, tokens and result.
3. Say what you lose when the browser runs inside someone else's server: our request guard.
4. Set safe flags for these servers, and cut their token cost with a tool allow list.

## Concept

Lesson 22 built browser tools in our own code. MCP servers offer the same thing, ready-made:

| | Our tools (lesson 22) | Playwright MCP | Chrome DevTools MCP |
|---|---|---|---|
| Tools | 4 | 25 | 38 |
| Snapshot | `aria_snapshot(mode="ai")` | the same kind (Playwright) | Chrome's accessibility tree |
| Extra | | tabs, files, dialogs, PDF, vision | console, network, performance traces |
| Request guard | **ours: every request through `check_url`** | **theirs**: `--allowed-origins`, which its help calls "not a security boundary" | none |

**What you lose.** In lesson 22, every request of the page went through our `route()` guard. When the
browser runs inside an MCP server, our code never sees those requests. Playwright MCP's own help says
that `--allowed-origins` "does not serve as a security boundary". So for untrusted pages, the real
boundary must be outside the browser: a container with no access to your network (step 38).

**Unsafe defaults.** Both servers start a **visible** browser and keep a **profile on disk** by
default. Chrome DevTools MCP also sends usage statistics to Google, and may send trace URLs to the
CrUX API. The lesson's `mcp.json` turns all of that off:

| Flag | Server | Why |
|---|---|---|
| `--headless` | both | no window |
| `--isolated` | both | a throwaway profile, no cookies or history kept |
| `--allowed-origins ${SITE_ORIGIN}` | playwright | a filter, not a boundary |
| `--no-usage-statistics`, `--no-performance-crux` | devtools | nothing is sent to Google |

## Code walk

| File | What it does |
|---|---|
| `mcp.json` | The two servers, pinned versions, safe flags |
| `main.py` | One task 4 ways: our tools, Playwright MCP, Playwright MCP with 4 tools, DevTools MCP |
| `test_main.py` | The safe flags are set, the versions are pinned, the score works |

## Run it

```bash
uv run python lessons/23_browser_mcp/main.py ollama:qwen38-27b
```

The task: find the Volt Cargo's price, then the status of order 13. Real run on 2026-12-19,
`qwen38-27b`:

| Way | Tools | Time | Input tokens | Both answers right |
|---|---|---|---|---|
| our tools | 4 | 8.9 s | **4,608** | yes |
| Playwright MCP | 25 | 13.9 s | 41,800 | yes |
| Playwright MCP, 4 tools kept | 4 | 13.4 s | 15,052 | yes |
| Chrome DevTools MCP | 38 | 16.8 s | 75,344 | yes |

What the numbers say:

1. **All four got it right.** The servers are good browser tools.
2. **Tool schemas are the main cost.** Each tool's description and schema is sent with every model
   call. Keeping 4 of Playwright MCP's 25 tools cut its tokens by 64% (41,800 to 15,052), with the
   same answer.
3. **Fewer calls, fewer tokens.** Our tools return a snapshot after every action, so the model needed
   3 calls. With Playwright MCP it took a separate snapshot after actions: 7 calls.

## When to use which

| Use | When |
|---|---|
| Our tools | The agent reads untrusted pages, and you need the request guard |
| Playwright MCP | A coding agent needs a full browser kit (tabs, uploads, dialogs), on trusted sites |
| Chrome DevTools MCP | Debugging a web app: console errors, network requests, performance |

## What can go wrong

| Problem | Cause | Fix |
|---|---|---|
| A browser window opens | No `--headless` | Add it |
| Logged-in state from an earlier run | No `--isolated` | Add it |
| Many tokens for a short task | All 25 or 38 tool schemas in every call | Keep only the tools you need (lesson 17) |
| DevTools MCP prints a notice about usage statistics | Its default | `--no-usage-statistics`, `--no-performance-crux` |
| `npx` downloads a new version | No pinned version | Pin it: `@playwright/mcp@0.0.88` |

## Exercises

1. Make a 4-tool allow list for DevTools MCP (`new_page`, `take_snapshot`, `fill`, `click`). Check:
   measure its tokens, and compare with the table.
2. Serve the trap page from `tests/test_browser.py` (an image from `169.254.169.254`) and open it with
   Playwright MCP. Check: our guard does not see the request. Read the server's console output.
3. Run with `llama3.1:8b`. Check: compare which way it handles best.

Next: lesson 24, use your own logged-in Chrome, one site at a time.
