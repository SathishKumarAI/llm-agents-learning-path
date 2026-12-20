"""Lesson 22: a real browser. Read a JavaScript page, fill a form, and click, all by ref.

Owns: the comparison (fetch against browser) and the demo run for lesson 22.
Does not own: the browser and its guard (agentkit.tools.browser) or the site (data/practice_site).

Run:  uv run python lessons/22_browser_tools/main.py [model]
      Needs Chromium once: uv run playwright install chromium
"""

import sys
import time
from urllib.parse import urlsplit

import httpx

from agentkit import config
from agentkit.agent import build_agent
from agentkit.models import get_model
from agentkit.practice_site import serve
from agentkit.tools.browser import Browser, make_browser_tools
from agentkit.tools.web import fetch

SYSTEM = (
    "You use a web browser. Start with browser_open. Read the snapshot, then act on elements by "
    "their ref (like e12). After an action, read the new snapshot. Answer briefly."
)
TASK = (
    "On the shop site at {site}/index.html: what is the price of the Volt Cargo? "
    "Then find the status of order 13."
)


def compare(site: str, browser: Browser) -> None:
    """The same JavaScript page, read with a plain HTTP GET and with the browser."""
    local = {urlsplit(site).netloc}
    with httpx.Client() as client:
        _, plain = fetch(f"{site}/products.html", client, allow=local)
    snapshot = browser.open(f"{site}/products.html")
    png = browser._run(lambda: str(len(browser._page_now().screenshot())))  # bytes, for size only
    print(f"  plain GET text has 'Volt Cargo': {'Volt Cargo' in plain}")
    seen = "Volt Cargo" in snapshot
    print(f"  browser snapshot ({len(snapshot)} characters) has 'Volt Cargo': {seen}")
    print(f"  a screenshot of the same page: {png} bytes of PNG")


def main(argv: list[str]) -> None:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[attr-defined]
    model = get_model(argv[1] if len(argv) > 1 else config.LLM_MODEL, temperature=0)
    with serve() as site:
        # Only the local practice site may be a local address.
        browser = Browser(allow={urlsplit(site).netloc})
        try:
            print("--- Step 1: a JavaScript page, with no browser and with one ---")
            compare(site, browser)

            print("--- Step 2: the agent uses the browser ---")
            agent = build_agent(model, make_browser_tools(browser), system_prompt=SYSTEM)
            start = time.perf_counter()
            messages = agent.invoke({"messages": [("user", TASK.format(site=site))]})["messages"]
            for m in messages:
                for call in getattr(m, "tool_calls", None) or []:
                    print(f"  {call['name']}({call['args']})")
            print(f"  A ({time.perf_counter() - start:.1f} s): {messages[-1].content}")
        finally:
            browser.close()


if __name__ == "__main__":
    main(sys.argv)
