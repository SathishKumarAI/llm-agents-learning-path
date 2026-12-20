"""Browser tools: open a page, read it as an accessibility snapshot, click and type by ref.

Owns: the Browser (one Playwright page on one worker thread), the request guard, and the tools.
Does not own: the URL rules (tools/web.py check_url) or what the agent may do on a page (lesson 26).
"""

import re
from collections.abc import Callable, Collection
from concurrent.futures import ThreadPoolExecutor
from typing import Any
from urllib.parse import urlsplit

from langchain_core.tools import BaseTool, tool
from playwright.sync_api import Error as PlaywrightError
from playwright.sync_api import Route, sync_playwright

from agentkit import config
from agentkit.tools.web import BlockedURLError, Resolver, check_url, dns

# e12 is an element; f2e12 is element 12 inside frame 2 (an iframe), as Playwright writes it.
_REF = re.compile(r"(f\d+)?e\d+")


class Browser:
    """One headless Chromium page. Every call runs on one worker thread (Playwright's sync API
    must stay on the thread that started it, and agents can call tools from other threads)."""

    def __init__(
        self,
        allow: Collection[str] = (),
        resolve: Resolver = dns,
        headless: bool = True,
        cdp_endpoint: str | None = None,
        approve_site: Callable[[str], bool] | None = None,
    ):
        """cdp_endpoint: attach to a running Chrome (lesson 24) instead of starting one.
        approve_site: asked once for each new host before the browser goes there; None = all."""
        self.allow, self.resolve, self.headless = set(allow), resolve, headless
        self.cdp_endpoint, self.approve_site = cdp_endpoint, approve_site
        self.approved: set[str] = set()
        self.refused: set[str] = set()  # a "no" is kept, so the person is not asked again
        self.blocked: list[str] = []  # requests that the guard stopped since the last snapshot
        self._worker = ThreadPoolExecutor(max_workers=1, thread_name_prefix="browser")
        self._pw: Any = None
        self._page: Any = None

    def _site_ok(self, url: str) -> bool:
        """True if this URL's host is approved. Asks the person once for each new host."""
        host = urlsplit(url).hostname or ""
        if self.approve_site is None or host in self.approved:
            return True
        if host in self.refused:
            return False
        if self.approve_site(host):
            self.approved.add(host)
            return True
        self.refused.add(host)
        return False

    def _run(self, fn: Callable[[], str]) -> str:
        return self._worker.submit(fn).result()

    def _guard(self, route: Route) -> None:
        """Every request of the page: navigation, redirect, image, script, the page's own fetch."""
        url = route.request.url
        if urlsplit(url).scheme in ("data", "blob", "about"):
            route.continue_()
            return
        if route.request.is_navigation_request() and not self._site_ok(url):
            self.blocked.append(f"{url} (not approved: {urlsplit(url).hostname})")
            route.abort("blockedbyclient")
            return
        try:
            check_url(url, self.resolve, self.allow)
        except BlockedURLError:
            self.blocked.append(url)
            route.abort("blockedbyclient")
            return
        route.continue_()

    def _page_now(self) -> Any:
        if self._page is None:
            self._pw = sync_playwright().start()
            if self.cdp_endpoint:
                # The person's own browser: open one new page in its existing context, and guard
                # only that page. Their other tabs are never touched.
                browser = self._pw.chromium.connect_over_cdp(self.cdp_endpoint)
                context = browser.contexts[0] if browser.contexts else browser.new_context()
                self._page = context.new_page()
                self._page.route("**/*", self._guard)
            else:
                browser = self._pw.chromium.launch(headless=self.headless)
                context = browser.new_context()
                context.route("**/*", self._guard)  # also covers pages that open in a new tab
                self._page = context.new_page()
            self._page.set_default_timeout(config.BROWSER_TIMEOUT_MS)
        return self._page

    def _snapshot(self) -> str:
        page = self._page_now()
        text = page.aria_snapshot(mode="ai")  # Playwright's AI mode: each element has [ref=eN]
        blocked = f"\n\nBlocked requests: {', '.join(self.blocked)}" if self.blocked else ""
        self.blocked = []
        out = f"URL: {page.url}\nTitle: {page.title()}\n\n{text}{blocked}"
        limit = config.MAX_TOOL_OUTPUT_CHARS
        return out if len(out) <= limit else out[:limit] + f"\n... cut at {limit} characters"

    def _locate(self, ref: str) -> Any:
        if not _REF.fullmatch(ref):
            raise ValueError(f"a ref looks like e12, not {ref!r}; take a snapshot to see the refs")
        locator = self._page_now().locator(f"aria-ref={ref}")
        if locator.count() == 0:
            raise ValueError(f"no element {ref} on this page now; take a new snapshot")
        return locator

    def _settle(self) -> None:
        # shortcut: a fixed wait for the page's scripts; a site with slow updates needs a wait-for.
        page = self._page_now()
        page.wait_for_timeout(config.BROWSER_SETTLE_MS)
        if page.url.startswith("chrome-error://"):  # a blocked navigation: back to the last page
            page.go_back()
            page.wait_for_timeout(config.BROWSER_SETTLE_MS)

    def open(self, url: str) -> str:
        check_url(url, self.resolve, self.allow)  # a clear error before the browser starts

        def go() -> str:
            if not self._site_ok(url):
                raise PermissionError(f"{urlsplit(url).hostname} is not approved for this browser")
            try:
                self._page_now().goto(url, wait_until="load")
            except PlaywrightError as error:
                raise ValueError(f"could not open {url}: {str(error).splitlines()[0]}") from None
            self._settle()
            return self._snapshot()

        return self._run(go)

    def snapshot(self) -> str:
        return self._run(self._snapshot)

    def click(self, ref: str) -> str:
        def go() -> str:
            self._locate(ref).click()
            self._settle()
            return self._snapshot()

        return self._run(go)

    def type(self, ref: str, text: str, submit: bool = False) -> str:
        def go() -> str:
            field = self._locate(ref)
            if field.evaluate("e => e.type") == "password":
                raise PermissionError(
                    "the agent never types into a password field; ask the person to sign in"
                )
            field.fill(text)
            if submit:
                field.press("Enter")
            self._settle()
            return self._snapshot()

        return self._run(go)

    def close(self) -> None:
        def stop() -> str:
            if self._pw is not None:
                if self.cdp_endpoint and self._page is not None:
                    self._page.close()  # only our page; the person's browser keeps running
                self._pw.stop()  # a launched browser stops; an attached one is only disconnected
                self._pw = self._page = None
            return ""

        self._run(stop)
        self._worker.shutdown()


def make_browser_tools(browser: Browser) -> list[BaseTool]:
    @tool
    def browser_open(url: str) -> str:
        """Open a web page in a real browser. Returns the page as a snapshot with [ref=eN] marks."""
        return browser.open(url)

    @tool
    def browser_snapshot() -> str:
        """The current page as a snapshot. Take a new one after the page changes."""
        return browser.snapshot()

    @tool
    def browser_click(ref: str) -> str:
        """Click the element with this ref (like e12) from the latest snapshot."""
        return browser.click(ref)

    @tool
    def browser_type(ref: str, text: str, submit: bool = False) -> str:
        """Type text into the field with this ref. submit=True presses Enter after it."""
        return browser.type(ref, text, submit)

    return [browser_open, browser_snapshot, browser_click, browser_type]
