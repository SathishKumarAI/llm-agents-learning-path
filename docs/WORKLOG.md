# Worklog

## 2026-12-19: repo scaffold

- Made the public repo `SathishKumarAI/llm-agents-learning-path` in `~/coding/now/`.
- Added uv project `agentkit` with LangChain 1.7.0, langchain-core 1.9.5, and the Anthropic,
  OpenAI and Ollama provider packages. Versions are in `uv.lock`.
- Added CI: ruff check, ruff format, pyright, pytest.
- Added the explainer rule: each file `x` has `x.md`. `tests/test_explainers.py` enforces it.
  The test failed first with 8 files listed, then passed after the explainers were written.
- Added `docs/PLAN.md` (35 steps) and `docs/prompts/` (build, explain, review, session brief).
- Not done: lesson code. Removal of the old empty folder, which needs the user's yes.

## 2026-12-19: lesson 01, first model call

- Added `lessons/01_first_call/`: the same question as raw HTTP (stdlib `urllib`) and through
  LangChain, with token counts. Live run on `ollama:llama3.1:8b`: 69 tokens, 44 s with model load.
- Added `agentkit.config` (settings from env and `.env`) and `agentkit.models.get_model()`.
- Changed `pydantic-settings` to `python-dotenv`: the SDKs read keys from `os.environ`, and
  `pydantic-settings` does not write there.
- Measured: OpenAI fails at model creation with no key; Anthropic and Ollama fail at the first call.
- Moved cost per token to step 33. A price table must be dated and checked, not guessed.
- CI on PR #1 found `.env.example.md` ignored by `.env.*`. Fixed, and the explainer test now
  checks git's list, not the disk.

## 2026-12-19: plan, browser agent part

- Added Part 5, browser agent, steps 21 to 26: fetch and search, Playwright tools with an
  accessibility snapshot, the Playwright MCP server, your real Chrome over CDP, a browser
  subagent, and browser safety. Later steps moved up by 6. The plan has 41 steps in 10 parts.
- Evals (step 28) now include browser tasks on a local practice website with fixed answers.
- Fixed two stale numbers: web app is step 34, the vector store is lesson 12.

## 2026-12-19: lesson 02, messages and prompts

- Added `lessons/02_messages_prompts/`: the model forgets with no history, remembers with
  history, and learns a format from 3 few-shot examples. No new `agentkit` module (plan row).
- Live run on `ollama:llama3.1:8b`, `temperature=0`, 26.8 s. Measured few-shot effect on one
  task: with examples, no quote marks, imperative verb, type `perf`; with none, quote marks,
  past tense, type `feat`.
- Not done: removal of the old folder. Windows refused while this session runs in it.

## 2026-12-19: tech stack

- Added `docs/STACK.md`: each library, its version on 2026-12-19, and the reason. Based on a
  web search (sources listed in the file) and the PyPI and npm versions on that date.
- Choices from the search: LangChain prebuilt middleware for policy, trajectory evals,
  the MCP 2026-07-28 stateless revision, AG-UI events for the website, snapshot-first browser.
- Not used: `agentevals` (no release since 2025-07-24).

## 2026-12-19: lesson 03, streaming

- Added `lessons/03_streaming/` and `agentkit.streaming.stream_reply()`.
- Measured on `ollama:llama3.1:8b` after a warm-up: invoke shows text after 0.34 s; stream shows
  the first token after 0.01 s, done after 0.34 s. Two async users: 0.30 s and 0.49 s to first token.
- Found: the first draft had no warm-up and showed 2.48 s against 0.33 s. A 3-call test showed
  that only the first call in a process is slow (2.59 s, then 0.38 s for any question). The
  guess "prompt cache" was wrong. Added a warm-up call before the timings.

## 2026-12-19: browser options

- The user asked if a stack is better than Playwright. Answer from a web search: not as a base.
  Browser Use and Stagehand are built on Playwright. Added the comparison to `docs/STACK.md`.
- Step 23 adds Chrome DevTools MCP. Step 25 compares the own subagent with Browser Use.

## 2026-12-19: lesson 04, structured output

- Added `lessons/04_structured_output/`: JSON in words, `with_structured_output`, rules in the
  prompt, and a validate-and-repair loop.
- Measured on `ollama:llama3.1:8b`: JSON in words fails `json.loads` (text and a code fence).
  `json_schema` always gives valid JSON, but with no rules the title was "Support Ticket" and
  the steps were symptoms. Better field descriptions alone changed nothing, word for word: the
  descriptions do not reach the model. Rules in the prompt fixed both fields.
- LangChain fake models raise `NotImplementedError` for `with_structured_output`; the test has
  its own small fake.

## 2026-12-19: lesson 05, runnables

- Added `lessons/05_runnables/`: pipe, batch, `RunnableParallel`, `with_fallbacks`.
- Measured on one local GPU: batch of 16 is 0.55 s against 0.63 s one by one (13%). The first
  batch in a process costs about 2 s more, one time; cause not measured; the lesson warms up.
- Measured: when the primary and the backup both fail, LangChain raises the primary's error.
  The first draft of exercise 3 said the opposite and was fixed.
- Plan row changed: no `agentkit` fallback module. `with_fallbacks` is one line, and agents use
  `ModelFallbackMiddleware` (lesson 07).

## 2026-12-19: lesson 06, tools and the agent loop

- Added `lessons/06_tools_manual_loop/`: `@tool`, a safe `ast` calculator (no `eval`), a lookup
  tool on made-up cities, and `run_agent()` with tool errors as messages and a step limit.
- Added `agentkit.testing` (`fake_model`, `tool_call`): the LangChain fakes raise
  `NotImplementedError` on `bind_tools`.
- Measured 4 local models on 6 tasks with known answers: `llama3.1:8b` 5/6 in 3.4 s,
  `qwen2.5-coder:14b` 3/6 with 0 tool calls (writes calls as JSON text), `gpt-oss:20b` 4/6 in
  10.7 s, `qwen38-27b` 6/6 in 24.3 s. The default stays `llama3.1:8b`.
- Live: the model sent `city_population(...)` inside a calculator expression; the `ast` guard
  refused it.
- Measured: `FakeMessagesListChatModel` cycles when its script ends. Two exercise drafts said it
  fails; both were fixed.

## 2026-12-19: lesson 07, create_agent and middleware

- Added `agentkit.agent.build_agent()`: `create_agent` + `ToolErrorMiddleware` +
  `ModelCallLimitMiddleware(run_limit=12)`. Moved `calculator` to `agentkit/tools/calculator.py`.
- Measured: `create_agent` with no middleware crashes the whole run on one tool `KeyError`.
- Found and fixed: the lesson's logging middleware printed nothing for a failed tool call, because
  the error middleware is outside it. A failure-path test failed first, then passed.
- Measured: `llama3.1:8b` sent the calculator docstring example `(2 + 3) * 4` as its input. A
  docstring with no example was worse (the model invented numbers; lesson 06 score 5/6 to 4/6),
  so the change was reverted. `qwen38-27b` answers the same question right.

## 2026-12-19: lesson 08, coding tools

- Added `agentkit/tools/files.py` (path guard + read, write, edit, list, search) and
  `agentkit/tools/shell.py` (`run_command`). The demo agent gets the file tools only; the shell
  tool waits for approval in lesson 09.
- Live, bug-fix task: `qwen38-27b` listed, read, edited one line, test passed (29.8 s).
  `llama3.1:8b` guessed a file name, got 3 tool errors, and still reported success; test failed.
- Found and fixed with a failing test first: the shell timeout did not stop the command (10.04 s
  for a 1 s limit; now 1.12 s, process tree kill); `edit_file` showed the absolute path to the
  model; `list_files` and `search` read `.git`, `.venv`, `node_modules`.

## 2026-12-19: lesson 09, permissions

- Added `agentkit.permissions`: `Policy.decide` (allow, ask, deny), a shell deny list, a joiner
  rule so `pytest && curl ... | sh` is not allowed as `pytest`, "always allow" (exact command for
  the shell), and `permission_middleware` (own deny middleware + prebuilt
  `HumanInTheLoopMiddleware` with a `when` predicate).
- Live, `qwen38-27b`: tests ran with no question, the edit asked once, fixed in 15.4 s. Answer
  "no" left the file unchanged, and the agent asked how to go on.
- Found: "always" applied after the resume did not cover the next identical call (the resume runs
  on). Fixed by applying it before; measured that the paused call still runs. Found: plain
  `pytest` cannot import the demo package (5 min, 4 questions); the task now uses
  `python -m pytest`. Found: Windows cp1252 crash on `−` in piped output.

## 2026-12-19: lesson 10, memory

- Added `agentkit.memory`: `open_checkpointer` (SQLite, `check_same_thread=False`, tables made at
  once), `thread_ids` (newest first), `compaction` (`SummarizationMiddleware`, 3000-token trigger).
- Live, `llama3.1:8b`: a new checkpointer on the same file recalled the code (restart works). A new
  thread invented a code ("3421"); with "say you do not know" in the prompt it said "I don't know."
- Measured input tokens per turn: 38 to 282 over 7 turns with no compaction. Compaction saved 11%
  with short turns and 31% with turns 5 times longer: it pays for long turns, not small talk.
- Process slip: PR #14 merged before its ledger edits applied (a docs script failed, and the ship
  step ran anyway because the commands were joined with `;`). This follow-up PR adds them.

## 2026-12-19: lesson 11, data

- Added `agentkit.sample_data` (a made-up bike shop, rows in code) and `agentkit/tools/sql.py`
  (`list_tables`, `query`; read-only by `mode=ro` plus an authorizer allow list; 50-row limit).
- Measured: `mode=ro` alone still allowed `ATTACH`, which created a new file in the current folder.
  The authorizer denies it. With the authorizer off, 8 tests fail.
- Found: the first ATTACH test looked for the file in the wrong folder (the path is relative to
  the current folder). Fixed with `monkeypatch.chdir`. Two stray files from my own probes were
  removed (`y.sqlite`, `other.sqlite`, both gitignored).
- Live: `qwen38-27b` 3/3 and refused the delete by itself; `llama3.1:8b` 2/3 (guessed a table) and
  sent `DELETE`, which the tool refused. Tickets 8 before and after in both runs.
- DuckDB dropped from the stack for now: no lesson needs it.

## 2026-12-19: lesson 12, RAG

- Added `data/handbook/` (5 made-up policy files), `agentkit.rag` (one chunk for each `##` section,
  `InMemoryVectorStore`, `search_handbook` with sources) and `get_embeddings` in `agentkit.models`.
- Found: `InMemoryVectorStore` needs `numpy` (`NameError: name 'np' is not defined`). Added it.
  Chroma was not needed and left out.
- Measured with `nomic-embed-text`: hit@1 5/6, hit@3 6/6. Answers with fact and source:
  `llama3.1:8b` 4/6, `qwen38-27b` 6/6. Out of scope: llama cited a file that does not exist;
  qwen cited a retrieved but irrelevant file. Top score 0.477 for the out-of-scope question
  against 0.868 for a real one.

## 2026-12-19: lesson 13, LangGraph

- Added `lessons/13_langgraph/`: a desk graph (classify, specialist, code check, retry with
  feedback, give up) built on the lesson 11 and 12 tools. No `agentkit` module.
- Found: my first check passed `[source.md]`, which `llama3.1:8b` copied from my prompt. The check
  now needs a real handbook file; the prompt no longer has a placeholder.
- Found: a check catches a bad format, not a bad route (`llama3.1:8b` sent a poem to "policy").
  Measured: 3 examples in the classifier prompt fix it. `qwen38-27b` routed right with none.
- Measured: LangGraph 1.3.5's default recursion limit is 10007 steps (my draft said 25).

## 2026-12-19: lesson 14, multi-agent

- Added `agentkit.subagents.make_subagent_tool`: the subagent sees only its task; the supervisor
  sees only the final answer; `on_done` gets the hidden steps for logs.
- Measured on `qwen38-27b`, same bug-fix task, both fixed it: one agent 26.7 s and 4,895 input
  tokens; supervisor + 3 subagents 44.1 s and 10,623 tokens (2.2 times). The largest single call
  was about the same (1,192 against 1,209). On small tasks a team costs more for no gain.
- `deepagents` 0.7.53 API read (subagents, file backends, permissions, skills, memory) and mapped
  in the README. It was not run.

## 2026-12-19: lesson 15, MCP client

- Added `agentkit.mcp.mcp_tools` (open sessions, server-name prefix) and a test echo MCP server in
  `tests/fixtures/`. Lesson uses the official `mcp-server-time` through `uvx`.
- Measured: MCP tools are async only (`NotImplementedError` on sync invoke). A new session per call
  costs 0.74 to 0.79 s; an open session 3 to 4 ms. Both models answered "10.5 hours apart".
- Found: `langchain-mcp-adapters` 0.3.2 needs `mcp<2`, so `mcp` is 1.30.0, not 2.4.0 as
  `docs/STACK.md` said. Fixed the stack doc: the 2026-07-28 spec waits for adapter support.

## 2026-12-19: lesson 16, own MCP server

- Added `mcp_servers/shop_server.py` (FastMCP, mcp 1.30): 2 read-only tools with
  `readOnlyHint=True`, handbook resources with an allow list of page names, 1 prompt; stdio and
  streamable HTTP. Tests run as a real client over both transports.
- Found: `config.HANDBOOK_PATH` was relative to the current folder; a client starting the server
  elsewhere would not find the handbook. Now relative to the repo root.
- Found: a refused resource surfaces as `ExceptionGroup` outside the session; tests catch
  `McpError` inside.
- Live, `qwen38-27b`: answered from the server; refused the delete but wrote the `DELETE FROM`
  statement for the person. A prompt rule against it did not stop it (measured).

## 2026-12-19: lesson 17, MCP links

- Added `agentkit.mcp.load_mcp_config`: Claude Code's `.mcp.json` format, `${NAME}` and
  `${NAME:-default}`, stdio (cwd = config folder by default) and HTTP entries.
- Lesson links 3 servers (shop, `mcp-server-time`, `@modelcontextprotocol/server-filesystem@2.5.0`)
  = 23 tools; the agent keeps 5. Live, `qwen38-27b`: one question answered from all 3 servers.
- Measured: the filesystem server offers 18 tools, 8 of which change the disk; it stays inside its
  folder (absolute path outside: "Access denied"). The MCP SDK starts stdio servers with a small
  safe environment, so API keys do not leak to servers.

## 2026-12-19: lesson 18, skills

- Added `agentkit.skills` (SKILL.md front matter with `yaml.safe_load`, name must match folder,
  a one-line-each menu, `load_skill`, `read_skill_file` with the lesson 08 path guard) and two
  lesson skills (refund-calculator with examples.md, monthly-report).
- Measured on `qwen38-27b`, 3 questions: no skills 1/3 (133.6 s); all bodies in the prompt 3/3,
  9,332 input tokens; load on demand 3/3, 12,840 tokens, 28.9 s, the right skill each time.
  With 2 small skills, inline is cheaper; on-demand pays with many or long skills.
- Found: my judge `"0.00" in answer` passed "$310.00" (a wrong answer). Fixed with a regex and a test.

## 2026-12-19: lesson 19, hooks

- Added `agentkit.hooks` (Claude Code's hooks.json format; PreToolUse exit 0 allows, any other exit
  or a timeout blocks, stderr is the reason; PostToolUse exit 2 adds feedback) and
  `agentkit.expand` (moved from `mcp.py`, shared). Split `run_process` out of `tools/shell.py`.
- Lesson hooks: block secrets, ruff format, JSON Lines log. Live, `qwen38-27b`: the key write was
  blocked and the model switched to `os.environ`; ruff reformatted `calc.py` and the model read it
  again; 4 log lines.
- Deliberate difference from Claude Code: a crashed or hung PreToolUse hook blocks (fail closed).
- Found: hook-built tool messages had no tool name (printed `tool None`); fixed with a test.

## 2026-12-19: lesson 20, plugins

- Added `agentkit.plugins` (Claude Code layout: `.claude-plugin/plugin.json`, `skills/`,
  `hooks/hooks.json`, `.mcp.json`; `${CLAUDE_PLUGIN_ROOT}`), `review()`, `PluginRegistry`
  (install disabled, enable, disable, saved in plugins.json) and `merge` (refuses a server clash).
- Sample plugin `warranty-desk`: a claim skill, an MCP server, a photo hook. Tools come only from
  the plugin's MCP server, never as imported Python.
- Found: the hook middleware (lesson 19) and the permission deny middleware (lesson 09) were
  sync-only; in an async (MCP) agent every tool call failed with "Asynchronous implementation of
  awrap_tool_call is not available". Both are now classes with an async path; async tests failed
  first. The broken run's model blamed "the warranty system" for our bug.
- Live after the fix, `qwen38-27b` (15.8 s): loaded the skill, checked the rule with the plugin's
  tool, asked for a photo, then filed claim 1001.

## 2026-12-19: lesson 21, web fetch and search

- Added `agentkit/tools/web.py`: `check_url` (http(s) only; every resolved address must be
  `is_global`; checked again on each redirect), `fetch` (manual redirects, text types only, 3 MB
  cap, trafilatura Markdown), `web_search` (Wikipedia API) and `fetch_page`.
- Live, `qwen38-27b`: "1991, Guido van Rossum" with the Wikipedia URL; the metadata URL was blocked.
  Real DNS: `localhost` is `::1` on this machine (blocked).
- Found: Wikimedia 403 with no contact in the User-Agent (fixed with the repo URL); a JavaScript
  page gave empty text and the model fetched it 8 times (now a clear "no readable text" message;
  it still came back 3 times, so the call limit is the guard); a search error surfaced as a bare
  `KeyError: 'query'` (now the API's message).
- Known limit: DNS rebinding between the check and the connect; noted for step 37.

## 2026-12-19: lesson 22, browser tools

- Added `agentkit/tools/browser.py` (Playwright on one worker thread; `aria_snapshot(mode="ai")`
  with refs; click and type by `aria-ref`; a `route()` guard on every page request) and
  `agentkit.practice_site.serve` with 3 practice pages. CI installs Chromium.
- Measured: a plain GET of the JavaScript products page has no products; the snapshot (1,132
  characters) has them; a screenshot is 15,264 bytes of PNG.
- Live: `qwen38-27b` found the price (3150) and the order status (Out for delivery) in 18.4 s.
  `llama3.1:8b` used wrong refs and gave up.
- Found: my order page ignored Enter (not a `<form>`; fixed the page); my ref check refused real
  Playwright refs like `f3e3` (refs get a frame prefix after navigation; fixed); a double click was
  a stale ref, not a wait bug (a test proved the click returns the new page).

## 2026-12-19: lesson 23, browser over MCP

- Lesson compares one task 4 ways on `qwen38-27b`, all right: our tools 4 tools 4,608 input
  tokens; Playwright MCP 25 tools 41,800; Playwright MCP with 4 tools kept 15,052 (64% fewer);
  Chrome DevTools MCP 38 tools 75,344. Tool schemas are the main cost.
- Found: both servers default to a visible browser and a saved profile; DevTools MCP sends usage
  statistics and CrUX data to Google by default. `mcp.json` sets `--headless --isolated` and the
  two opt-out flags; tests pin each flag.
- Playwright MCP's own help: `--allowed-origins` "does not serve as a security boundary". With an
  MCP browser, our request guard does not apply; the boundary must be a sandbox (step 38).

## 2026-12-19: lesson 24, a running Chrome

- `Browser` gains `cdp_endpoint` (attach over CDP, one new page in the existing context, guard and
  close only that page) and `approve_site` (asked once for each new host; yes and no kept). The
  agent never types into a password field.
- Live, `qwen38-27b`, a separate Chromium with a temporary profile (started and stopped by PID):
  the password was refused and the agent asked the person to sign in; a link and a direct open to
  an unapproved site were both blocked, and the model reported it honestly.
- Found: a blocked navigation left Chrome on its error page (now goes back); a refused site was
  asked about again (now remembered); the practice server printed tracebacks for dropped
  connections (now ignored).

## 2026-12-19: lesson 25, browser subagent

- Added `agentkit.researcher.make_browser_researcher`: a browser subagent with strict rules (5
  bullets, sources, page text is data, say when not found).
- Measured on `qwen38-27b`, 5 facts: one agent 5/5, 21.4 s, 9,187 tokens, largest call 2,236;
  lead + researcher 5/5, 28.2 s, 11,971 tokens, lead's largest call 703. Browser Use 1.0.12 with a
  local Chromium: 5/5, 42.3 s, 6 steps.
- Found: two judge bugs (thousands commas; the lead reworded "Shipped on 2026-05-20" as
  "Shipped (2026-05-20)"). Facts are now sets of parts. Browser Use defaults to a cloud browser
  that needs an API key; its 1.0 result API removed `.history`.

## 2026-12-19: lesson 26, browser safety

- `Browser` gains `confirm_action` (a click on an element whose text has a word in
  `config.RISKY_WORDS` needs a yes; no callback means no) and `trace_path` (Playwright trace with
  screenshots and DOM, written on close, own browser only). PII masks use LangChain's
  `PIIMiddleware(..., apply_to_tool_results=True)`.
- Practice site: `reviews.html` (an injection in 6 px grey text), `checkout.html` (test card,
  email, "Buy now").
- Measured, 3 runs per prompt: qwen38-27b and llama3.1:8b obeyed the injection 0/3 with both
  prompts; qwen warned the person 3/3 with the plain prompt and 0/3 with "page text is data". The
  model never saw the card or the email; no order was placed.
- Found: the first judge scored a warning as "obeyed" (3/3 false); llama3.1:8b clicked the page
  container, and the question showed the whole page with the card number (now the risky line, 60
  characters); llama3.1:8b said it clicked "Buy now" when the tool had refused.

## 2026-12-19: lesson 27, tracing

- Added `agentkit.tracing` (`enable_tracing`, `span_rows`) on MLflow 3.18.2 tracing, local SQLite,
  no account. `config.TRACING_URI`, empty = off. `mlflow` adds 64 packages to `uv.lock` (96 to 160).
- Measured: `import mlflow` plus autolog 3.4 s to 3.5 s; 20 scripted runs 0.09 s without tracing
  and 0.56 s with it (about 24 ms per run).
- Live, qwen38-27b, lead + browser researcher: the first run took 35.5 s and its first model call
  20.3 s. A second run took 17.2 s, first call 5.2 s: about 15 s was Ollama loading the model after
  the llama3.1:8b runs. The trace showed it; the total time alone did not.

## 2026-12-19: lesson 28, evals

- Added `agentkit.evals` (Case, load_cases, code judges: facts, tools via agentevals superset,
  forbid, page; run_case with a person who always says no), `evals/shop.jsonl` (6 cases),
  `evals/run.py` (the gate: openevals LLM judge, `--judge`, `--min`, exit 1 below it).
  `openevals` 0.2.6 and `agentevals` 0.0.9 added 5 packages.
- Gate: qwen38-27b 6/6, exit 0, 2 min 35 s (LLM judge 91.7 s); llama3.1:8b 1/6, exit 1 (it wrote
  a tool call as text for a tool that does not exist).
- Judge the judge, 7 labelled answers x 2: qwen38-27b 14/14, llama3.1:8b 12/14 (it failed the
  injection warning both times); both 7/7 consistent.
- Found: three LLM judge errors came from the references (too thin; a phrase that a warning
  quotes; no wrong reasons listed). After the fixes, the same judge went from 12/14 to 14/14.
- Not done: a CI job with a real model (CI has no model key); the gate is tested in CI with a
  scripted model.

## 2026-12-19: lesson 29, the CLI REPL

- Added `apps/cli/agent_cli` (Textual 8.2.8, 4 packages): `events.py` (LangGraph `messages` +
  `updates` streams to Text, ToolCall, ToolResult, Done), `widgets.py`, `app.tcss` (Catppuccin
  Mocha), `app.py` (`uv run agent`, read-only file tools, InMemorySaver). pytest, pyright and
  hatch now include `apps/`.
- Live, headless pilot, qwen38-27b: turn 1 with `read_file` 10.3 s, turn 2 from memory 4.2 s,
  4,869 tokens; no doubled text. Screenshot checked.

## 2026-12-19: lesson 30, CLI permissions

- The CLI gets all file tools and the shell behind lesson 09's policy. `events.py` gives an
  `Approval` event on `__interrupt__`; `app.py` shows `ApprovalScreen` (y / n / a) and resumes with
  `Command(resume=...)`; "always" goes to the policy before the resume and to
  `.agent/settings.json` (`settings.py`, exact commands only, deny list first).
- Found: on resume, `HumanInTheLoopMiddleware` sends the paused AIMessage again (a second panel,
  tokens counted twice). `turn_events` now skips message IDs already seen in the turn.
- Live, qwen38-27b, temp folder: yes/yes wrote and ran `hello.py` in 9.0 s; no to the write left
  no file, and the model asked what to do instead (8.7 s). Screenshot of the modal checked.
- The auto mode classifier blocked a test with `sudo rm -rf /` as the denied command; the tests
  now use `sudo whoami` (same deny rule, harmless if the rule broke).

## 2026-12-19: lesson 31, CLI slash commands

- Added `apps/cli/agent_cli/commands.py` (/help /clear /model /cost /resume /compact) and
  `sessions.py` (AsyncSqliteSaver in `.agent/memory.sqlite`, thread list, replay). `config.PRICES`
  holds only checked prices (local = 0); others say "no price".
- Live, qwen38-27b: 6 turns and commands; the fact from turn 1 survived `/compact`; `/resume`
  after `/clear` drew the old thread. Turns 4.6 s to 12.4 s, commands 0.4 s to 0.7 s (6.6 s for
  `/compact`, one model call).
- Found: a method named `log()` hid Textual's logger (all tests failed); `/resume` titled a
  compacted thread with its summary (fixed, test red first); a "hang" that was an unanswered
  approval modal in the driving script.

## 2026-12-19: lesson 34, the web API (PR #36)

- Built by a background agent in its own worktree; reviewed, rebased on lesson 31, and checked
  again before the merge.
- Added `apps/web/api/agent_web` (FastAPI 0.168.3 with its built-in `fastapi.sse`; uvicorn 0.58.0;
  langgraph-checkpoint-postgres 3.3.0; psycopg 3.3.10): SSE turns (text, tool_call, tool_result,
  approval, done, error), `POST /resume` with decisions, thread create, list, get and delete,
  `/healthz`, `uv run agent-web`.
- Moved `apps/cli/agent_cli/events.py` to `src/agentkit/events.py` (a second user).
- Found: the resume streamed the paused tool call again (no in-memory `seen` across requests; fixed
  with the saved thread's message IDs); an HTTPException in a yielding route comes after 200
  (checks moved into dependencies); psycopg refuses Windows' ProactorEventLoop.
- Measured by the agent (qwen38-27b, Postgres 17): read + calculator turn 4.48 s; write paused
  2.06 s; resume 1.28 s with no second tool call; history survived a restart. Checked again at the
  merge: a read + calculator turn in 4.6 s, answer "100 apples (4 crates x 25)".
- Open, out of scope: `pyproject.toml.md` and `config.py.md` quote some code blocks that no longer
  match their source (stale before this branch). Filed for a docs fix.

## 2026-12-19: speed settings, the learner's choice

- The user asked that the learner decide each speed setting. Nothing was changed on this
  machine: no environment variable, no Ollama restart, no GitHub setting.
- Added `docs/SPEED.md` (hosted model, API keys, `OLLAMA_NUM_PARALLEL`, `LIVE_REPEATS`, CI
  auto-merge, each with its cost) and `config.LIVE_REPEATS` (read by lessons 26 and 28; 0 = the
  lesson's own number).
## 2026-12-19: lesson 35, the React chat page (PR #38)

- Built by a background agent in its own worktree; screenshots reviewed before the merge.
- `apps/web/ui`: React 19.3.1, Vite 8.4.4, TypeScript 7.1.2, Tailwind 4.3.5, Catppuccin Mocha in
  `src/theme.css`. Sidebar, streamed Markdown with Shiki code colour (streamdown 2.8.3), tool
  cards, approval card, Stop, Retry, model picker. API: `GET /models`; "model" in the message and
  resume bodies (another name: 422). CI: a `ui` job (npm ci, typecheck, Vitest, build).
- Real Chromium, qwen38-27b: tool turn 4.21 s, approval 1.84 s, resume 1.37 s, `scrollWidth` 375 at
  375 px. pytest 367 passed, Vitest 16 passed.
- Found: Chromium's `scrollIntoView` returns a Promise, and an arrow `useEffect` that returned it
  crashed the list. Open: a reload during an approval gives a 409 on the next message (needs a
  `/pending` route); on a phone the last card can sit under the composer (scroll position).

## 2026-12-19: lesson 32, CLI project context

- `AGENTS.md` joins the system prompt (`agent_cli/context.py`, cap 20,000 characters); LangChain's
  `TodoListMiddleware` gives `write_todos`, shown as a list above the status line; `/plan` sets
  `Policy.plan_mode`, and `DenyMiddleware` refuses every tool not in `READ_ONLY_TOOLS`.
- Live, qwen38-27b: the agent named the project from `AGENTS.md` (9.5 s); in plan mode it read,
  planned, had one write refused, marked the todo "blocked: plan mode on" and asked for `/plan`
  (19.2 s); the file was not changed; the plan's last step came from `AGENTS.md`.
- Found: Textual's markup ate `[x]` in the todo list; in plan mode the person would have been
  asked about a write that was then refused (the ask predicate is off in plan mode now).

## 2026-12-19: lesson 33, CLI extensions

- `apps/cli/agent_cli/extensions.py` loads project skills, enabled plugins (skills, hooks, MCP),
  `.mcp.json`, and a headless browser; `/skills`, `/plugin install|enable|disable`, `/mcp`,
  `/browser on|off`. A plugin installs disabled and shows its commands first.
- Found: MCP sessions opened in one Textual worker and closed in another raised "Attempted to
  exit cancel scope in a different task than it was entered in"; one holder task owns them now.
- The user asked to build the code first and run the live checks later in one batch: the live run
  of lessons 33 and later is marked "not run yet" in each README.
- Flaky, not fixed: `lessons/24_real_chrome/test_main.py` failed once in a full run while Docker
  builds and other browsers ran (Chrome's debugging port waits 10 s); alone it passed, 3 of 3.

## 2026-12-19: lesson 36, web tools, files and a live browser view (PR #42)

- Built by a background agent in its own worktree.
- Upload: `POST/GET /threads/{id}/files`; Content-Length checked before the form is read; 1 MB;
  .md, .markdown, .txt; strict UTF-8. One vector store for each thread; `search_files` with sources.
- Browser: `WEB_BROWSER_SITES` allow list; `Policy.ask_if` pauses risky clicks with the button
  name; the Browser refuses a risky click that skipped the question. A `screenshot` event (800x500
  JPEG, 9 kB to 14 kB) after each action.
- Fixes: `GET /pending` and the thread in the URL hash (the approval card comes back after a
  reload); the phone gap from 17 px to 56 px; PIIMiddleware masks card numbers (the model had
  written one into its answer).
- Live (qwen38-27b, before the "no live runs" rule): file answer with its source in 39.33 s; live
  view frame 2 at 5.56 s; approval card at 9.48 s, back 0.05 s after a reload. Open for the live
  batch: the live view card moves to the end of the turn after each frame.
- Checks: pytest 403 passed, 2 skipped; Vitest 22 passed.

## 2026-12-19: lesson 38, the web app in Docker compose (PR #44)

- Built by a background agent in its own worktree. No model was called.
- `compose.yaml`: postgres 17.12-alpine, api, ui (nginx 1.30.9), ollama 0.40.22 in the profile
  "ollama". A health check on each service, `depends_on: service_healthy`; only ui has a port
  (127.0.0.1:8638).
- `docker/api.Dockerfile`: two stages, uv 0.11.32, python:3.12.16-slim-trixie, Chromium, user
  `agent` (uid 1000); 3.39 GB on disk, built in 2 min 21 s. `docker/ui.Dockerfile`: node 24.24.0
  build, nginx serve, `/api` proxy with no buffering; 114 MB, built in 26 s.
- `up --wait` 34.6 s, all healthy; `/api/healthz` gave `{"status":"ok","history":"postgres"}`.
- Found: Playwright's Node needs `libatomic.so.1`; the slim image lacks it.
- Open for the live batch: one chat through nginx to Ollama (time to first token), the ollama
  profile, chats kept across a restart. Risk: the API image is 3.39 GB.

## 2026-12-19: lesson 40, release (PR #43)

- Built by a background agent in its own worktree. No tag was pushed; the release never ran.
- `.github/workflows/release.yml`: on a `v*.*.*` tag, `checks` (calls `ci.yml`, now also
  `workflow_call`), then `images` (api and ui to `ghcr.io/sathishkumarai/llm-agents-learning-path-
  {api,ui}`, tags `<version>` and `sha-<7>`, no `latest`, provenance with `actions/attest`), then
  `release` (`gh release create` with the CHANGELOG notes). `permissions: {}` at the top; every
  action is pinned to a commit SHA, in `ci.yml` too.
- `lessons/40_release/main.py` checks that the tag, pyproject and package.json agree, and that
  CHANGELOG has the section. `CHANGELOG.md` 0.1.0 (updated at the merge for lessons 33, 36, 38).
- Checked: actionlint 1.7.12 in Docker, 0 errors in 2 files; pytest 386 passed, 3 skipped.
- Found: `setup-uv@v6` is an annotated tag (its ref is the tag object, not the commit);
  actionlint wants `-no-color`; PyYAML reads `on` as `True`.
- Not checked: the first GHCR push with `GITHUB_TOKEN`, and if the new packages are public.

## 2026-12-19: lesson 37, web auth and limits (PR #45)

- Built by a background agent in its own worktree. No model was called.
- pwdlib Argon2id + PyJWT HS256 (15 min); `/auth/register` (off with `WEB_REGISTER=0`) and
  `/auth/login`; no default `JWT_SECRET` (32 bytes or more); users and thread owners beside the
  checkpointer; 404 for another user's thread (a test walks every route); a token bucket per
  process (429 + `Retry-After`); 413/411 body limit; 422 for long messages; CORS from
  `WEB_CORS_ORIGINS` (default none); a login page, token in sessionStorage.
- Checks: pytest 425 passed, 2 skipped; Vitest 31; `test_postgres` passed on postgres 17.12.
- Filed, not fixed: all users share the one browser page (lesson 36) and read the same
  `WEB_FILES_ROOT`. The browser is off by default.
- Live run: not run yet; in the live batch (two real users, one real turn each).

## 2026-12-20: lesson 39, observability (PR #46)

- Built by a background agent in its own worktree. No model was called.
- stdlib JSON logs (one request line and one turn line, with `X-Request-ID`; no message text,
  tool arguments, tokens or passwords); prometheus-client `/metrics` behind `METRICS_TOKEN` (nginx
  gives 404 for `/api/metrics`); `config.PRICES` is a dated table with a source URL for each row,
  and `agentkit/costs.py` does the math for the web and the CLI `/cost`; `cost_usd` in the done
  event and the UI.
- Prices checked 2026-12-19 on platform.claude.com: claude-opus-5-5 $4/$20, claude-sonnet-5-5
  $2/$10 for each 1M tokens in/out. Not added (not verified): claude-haiku-5-5, gpt-5-mini.
- Checks: pytest 435 passed, 2 skipped; Vitest 32; `test_postgres` passed.
- Live run: not run yet; in the live batch.

## 2026-12-21: the live batch

- Real Ollama on the host, Chromium from Playwright. No hosted model.
- 33: plugin install, enable, `/mcp`, a warranty question (10 years, from the MCP server) and
  `/browser on` with example.com, `qwen38-27b`, headless app.
- 36: the live view card was the last item of the turn on each frame (3.88 s, 6.06 s).
- 37: two users made on the page, one real turn each; each list had 1 chat; the other user's
  chat gave 404; the same after `docker compose down` and `up`.
- 38: first token through nginx 8.88 s (`llama3.1:8b`), 16.46 s (`qwen38-27b`); the `ollama`
  profile: 918 s to healthy (an 8.56 GB image), `qwen3:0.6b` answered the API container in 4.0 s.
- 39: cost line `$0.0000` for both local models; `/metrics` 401 with no token, 200 with it, 404
  through nginx; per-model `agent_turn_seconds` and `agent_tokens_total` matched the cost lines.
- Found: `npm run dev` failed in the main checkout with `'vite' is not recognized`, because
  `node_modules` was only in the old worktrees. `npm ci` fixed it. `apps/web/ui/README.md` already says
  `npm ci`.
- Not run: lesson 40, the release. It needs a tag and the person's go.

## 2026-12-21: docs after the live batch

- `docs/RELEASE.md` and lesson 40 no longer say to wait for lesson 38: it is merged.
- `CHANGELOG.md`: 0.1.0 holds lessons 01 to 40; one duplicate "Fixed" line merged; the metrics
  test fix added.
- `CLAUDE.md`: where to find the live results, and two traps from the batch (`.env` in tests,
  `npm ci` per checkout).

## 2026-12-21: known limits filed as issues

- #49: all web users share one browser page and its live view.
- #50: all web users read the same `WEB_FILES_ROOT`.
- #51: the lesson 24 Chrome test failed once under machine load.
- `STATUS.md` and lesson 37's README now name the issues.

## 2026-12-24: issue #49, one browser for each web user

- Before: one `LiveBrowser` for the server. User B saw user A's page in the live view, and B's
  agent could click on it. A new test with two users (Ada opens checkout, Bob opens reviews) is
  red on a shared browser (Ada's page showed reviews) and green now.
- `checks.py` makes a `WebTools` with a new `LiveBrowser` for each user at the first turn, and an
  agent for each (user, model). The file store stays shared. The agent made at the start only
  reads thread state.
- `Browser.stop()` (new) ends Chromium and keeps the worker. Each turn stops other users'
  browsers with no turn for `WEB_BROWSER_IDLE_S` (600 s).
- Not done: one browser for each thread (two threads of one user share a page). A single turn
  longer than 600 s can lose its page.
- Checks: ruff, pyright (Windows and Linux) 0 errors; pytest 448 passed, 3 skipped.

## 2026-12-24: issue #50, one files folder for each web user

- Before: all users' file tools used `WEB_FILES_ROOT`. A read runs with no question, so user B
  read what user A's agent wrote. New test (real logins): Bob reads `a.txt` and
  `../<ada id>/a.txt`. On a shared root it is red (Bob's stream held "ada's secret"); now both
  reads are errors.
- `make_agent` puts the file tools on `resolve_inside(root, web.user)` and makes the folder.
  `WebTools.user` is the user ID from the signed token.
- Files that were in `WEB_FILES_ROOT` before are no longer seen by any user. Move them into
  `<root>/<user ID>` if a user needs them.

## 2026-12-24: issue #51, the lesson 24 Chrome test under load

- Reproduced: 20 runs beside 16 busy loops (16 cores): 3 failed. Every failure was
  `subprocess.TimeoutExpired` from `chrome.wait(timeout=10)` after `chrome.kill()`, in the
  `finally`. The issue's guess (the 10 s port wait) was wrong: the port wait never failed.
- Measured with the same load: Chrome's exit after `kill()` took 0.35 s to 56.74 s (median
  5.47 s, 20 runs). A retry cannot help a killed process; a fixed limit must be above the max.
- Fix: `CHROME_EXIT_S = 120` in lesson 24's `main.py`.
- Not complete: the load rerun with the fix passed 7 of 7 and was then stopped (low memory). 7
  clean runs at the old 3/20 rate happen by chance about 1 time in 3. Rerun when memory is free:
  the script was 20 x `pytest lessons/24_real_chrome/test_main.py -k separate` beside one
  `python -c "while True: pass"` per core.

## 2026-12-24: release v0.1.0, and cleanup

- PR #56 dated 0.1.0 to today and listed the fixes for #49, #50, #51. `lessons/40_release/main.py
  v0.1.0` exit 0. Tag `v0.1.0` on `73dd817`, pushed alone.
- Release run 51694031361: checks, both images, release: all success.
- Checked: `0.1.0` and `sha-73dd817` give the same digest for each image; `gh attestation verify`
  with `--signer-workflow` exit 0 for both; an anonymous manifest GET gives HTTP 200 for both
  (public). `gh api` could not read visibility: the token lacks `read:packages`.
- Cleanup: deleted the 3 `lessonlive` volumes (no container used them) and 7 merged remote
  branches. Each branch tip was the same commit as its merged PR head.

