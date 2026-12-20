import socket
import subprocess
import sys
import time
from pathlib import Path
from urllib.parse import urlsplit

import httpx
import pytest
from playwright.sync_api import sync_playwright

from agentkit.practice_site import serve
from agentkit.tools.browser import Browser

LOGIN = """<h1>Sign in</h1><form>
<label for="u">Email</label><input id="u" type="email">
<label for="p">Password</label><input id="p" type="password">
<button>Sign in</button></form>
<a href="https://en.wikipedia.org/wiki/Bicycle">Bicycles on Wikipedia</a>"""


@pytest.fixture
def site(tmp_path: Path):
    (tmp_path / "login.html").write_text(LOGIN, encoding="utf-8")
    with serve(tmp_path) as base:
        yield base


def ref(snapshot: str, text: str) -> str:
    line = next(line for line in snapshot.splitlines() if text in line)
    return line.split("[ref=")[1].split("]")[0]


def test_the_first_visit_to_each_site_asks_once(site):
    asked: list[str] = []
    b = Browser(allow={urlsplit(site).netloc}, approve_site=lambda host: asked.append(host) or True)
    try:
        b.open(f"{site}/login.html")
        b.open(f"{site}/login.html")
    finally:
        b.close()
    assert asked == [urlsplit(site).hostname]


def test_a_refused_site_is_not_opened(site):
    b = Browser(allow={urlsplit(site).netloc}, approve_site=lambda host: False)
    try:
        with pytest.raises(PermissionError, match="not approved"):
            b.open(f"{site}/login.html")
    finally:
        b.close()


def test_a_link_to_an_unapproved_site_is_blocked_with_no_request_sent(site):
    host = urlsplit(site).hostname
    b = Browser(allow={urlsplit(site).netloc}, approve_site=lambda h: h == host)
    try:
        page = b.open(f"{site}/login.html")
        out = b.click(ref(page, 'link "Bicycles on Wikipedia"'))
    finally:
        b.close()
    assert "not approved: en.wikipedia.org" in out
    assert "/login.html" in out.splitlines()[0]  # still on the first page


def test_the_agent_never_types_into_a_password_field(site):
    b = Browser(allow={urlsplit(site).netloc})
    try:
        page = b.open(f"{site}/login.html")
        b.type(ref(page, 'textbox "Email"'), "ada@example.com")  # a normal field is fine
        with pytest.raises(PermissionError, match="never types into a password field"):
            b.type(ref(page, 'textbox "Password"'), "hunter2")
    finally:
        b.close()


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


# On Linux (Ubuntu 23.10+), Chrome's sandbox cannot start for a normal user. Playwright's own
# launch passes --no-sandbox there too. The first CI run failed with ECONNREFUSED without it.
NO_SANDBOX = ["--no-sandbox"] if sys.platform.startswith("linux") else []


def test_cdp_attaches_to_a_running_chrome_and_leaves_it_running(site, tmp_path):
    # A separate Chromium with its own temporary profile: never the person's real browser.
    with sync_playwright() as p:
        executable = p.chromium.executable_path
    port = free_port()
    chrome = subprocess.Popen(
        [executable, f"--remote-debugging-port={port}", f"--user-data-dir={tmp_path / 'profile'}",
         "--headless=new", "about:blank", *NO_SANDBOX],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )  # fmt: skip
    try:
        endpoint = f"http://127.0.0.1:{port}"
        for _ in range(100):
            try:
                httpx.get(f"{endpoint}/json/version", timeout=0.2)
                break
            except httpx.TransportError:
                time.sleep(0.1)
        else:  # the loop never broke: say so, instead of a confusing error later
            raise RuntimeError(f"Chrome did not open its debugging port (exit {chrome.poll()})")
        b = Browser(allow={urlsplit(site).netloc}, cdp_endpoint=endpoint)
        try:
            assert "Sign in" in b.open(f"{site}/login.html")
        finally:
            b.close()
        assert chrome.poll() is None  # our close did not stop the person's browser
    finally:
        chrome.kill()
        chrome.wait(timeout=10)


def test_a_refused_site_is_not_asked_about_again(site):
    # Live, the person was asked twice about the same site after saying no.
    asked: list[str] = []
    b = Browser(allow={urlsplit(site).netloc}, approve_site=lambda h: asked.append(h) or False)
    try:
        for _ in range(2):
            with pytest.raises(PermissionError):
                b.open(f"{site}/login.html")
    finally:
        b.close()
    assert len(asked) == 1
