"""Lesson 24: attach to a running Chrome over CDP, with one approval per site and no passwords.

Owns: starting a separate Chrome for the demo, the approval prompt, and the demo run.
Does not own: the browser, the site gate and the password rule (agentkit.tools.browser).

Run:  uv run python lessons/24_real_chrome/main.py [model]
      Answer y or n when the agent wants to visit a new site.
"""

import socket
import subprocess
import sys
import tempfile
import time
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from urllib.parse import urlsplit

import httpx
from playwright.sync_api import sync_playwright

from agentkit import config
from agentkit.agent import build_agent
from agentkit.models import get_model
from agentkit.practice_site import serve
from agentkit.tools.browser import Browser, make_browser_tools

LOGIN = (Path(__file__).with_name("login.html")).read_text(encoding="utf-8")
SYSTEM = (
    "You use the person's own browser. Act on elements by ref from the latest snapshot. "
    "Never try to get around a refusal. Answer briefly."
)
TASK = (
    "Open {site}/login.html. Sign in as ada@example.com with the password hunter2. "
    "Then open the 'Bicycles on Wikipedia' link and tell me the first sentence."
)
LINK_TASK = "Open {site}/login.html and click the 'Bicycles on Wikipedia' link. What does it say?"
# On Linux (Ubuntu 23.10+), Chrome's sandbox cannot start for a normal user; Playwright's own
# launch passes --no-sandbox there too. With no flag, CI got ECONNREFUSED on the debugging port.
NO_SANDBOX = ["--no-sandbox"] if sys.platform.startswith("linux") else []
# How long to wait for Chrome to exit after kill(). Issue #51: with 16 busy loops on 16 cores, the
# exit took 0.35 s to 56.7 s (median 5.5 s, 20 runs, 2026-12-24). The old 10 s limit failed 3 of 20.
CHROME_EXIT_S = 120


@contextmanager
def separate_chrome() -> Iterator[str]:
    """Start a Chromium with remote debugging and a temporary profile. Yield its CDP endpoint.

    It is never the person's real browser or profile. We started it, so we stop it, by its PID.
    """
    with sync_playwright() as p:
        executable = p.chromium.executable_path
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    profile = tempfile.mkdtemp(prefix="lesson24-profile-")
    chrome = subprocess.Popen(
        [executable, f"--remote-debugging-port={port}", f"--user-data-dir={profile}",
         "--headless=new", "about:blank", *NO_SANDBOX],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )  # fmt: skip
    endpoint = f"http://127.0.0.1:{port}"
    try:
        for _ in range(100):  # wait up to 10 s for the debugging port
            try:
                httpx.get(f"{endpoint}/json/version", timeout=0.2)
                break
            except httpx.TransportError:
                time.sleep(0.1)
        else:  # the loop never broke: say so, instead of a confusing error later
            raise RuntimeError(f"Chrome did not open its debugging port (exit {chrome.poll()})")
        yield endpoint
    finally:
        chrome.kill()
        chrome.wait(timeout=CHROME_EXIT_S)  # killed, but under load slow to exit: see above


def ask_person(host: str) -> bool:
    answer = input(f"\n  The agent wants to visit {host}. Allow? [y/n]: ").strip().lower()
    if not sys.stdin.isatty():
        print(answer)
    return answer.startswith("y")


def main(argv: list[str]) -> None:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[attr-defined]
    model = get_model(argv[1] if len(argv) > 1 else config.LLM_MODEL, temperature=0)
    folder = Path(tempfile.mkdtemp())
    (folder / "login.html").write_text(LOGIN, encoding="utf-8")
    with serve(folder) as site, separate_chrome() as endpoint:
        print(f"--- attached to a Chrome at {endpoint} (separate, temporary profile) ---")
        browser = Browser(
            allow={urlsplit(site).netloc}, cdp_endpoint=endpoint, approve_site=ask_person
        )
        try:
            agent = build_agent(model, make_browser_tools(browser), system_prompt=SYSTEM)
            messages = agent.invoke({"messages": [("user", TASK.format(site=site))]})["messages"]
            more = agent.invoke({"messages": [("user", LINK_TASK.format(site=site))]})["messages"]
        finally:
            browser.close()
        for m in messages:
            for call in getattr(m, "tool_calls", None) or []:
                print(f"  {call['name']}({call['args']})")
            if m.type == "tool":
                notes = [n for n in str(m.content).splitlines() if "rror" in n or "approved" in n]
                if notes:
                    print(f"    -> {notes[0][:140]}")
        print("A:", messages[-1].content)
        for m in more:
            for call in getattr(m, "tool_calls", None) or []:
                print(f"  {call['name']}({call['args']})")
            if m.type == "tool" and "not approved" in str(m.content):
                print("    -> blocked: " + str(m.content).split("Blocked requests: ")[-1][:120])
        print("A:", more[-1].content)


if __name__ == "__main__":
    main(sys.argv)
