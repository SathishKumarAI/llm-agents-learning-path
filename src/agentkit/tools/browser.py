"""Browser tools: open a page, read it as an accessibility snapshot, click and type by ref.

Owns: the Browser (one Playwright page on one worker thread), the request guard, and the tools.
Does not own: the URL rules (tools/web.py check_url) or the risky words (config.RISKY_WORDS).
"""

import re
from collections.abc import Callable, Collection
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

from langchain_core.tools import BaseTool, tool
from playwright.sync_api import Error as PlaywrightError
from playwright.sync_api import Route, ViewportSize, sync_playwright

from agentkit import config
from agentkit.tools.web import BlockedURLError, Resolver, check_url, dns

# e12 is an element; f2e12 is element 12 inside frame 2 (an iframe), as Playwright writes it.
_REF = re.compile(r"(f\d+)?e\d+")
_RISKY = re.compile(rf"\b({'|'.join(config.RISKY_WORDS)})\b", re.IGNORECASE)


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
        confirm_action: Callable[[str], bool] | None = None,
        trace_path: str | Path | None = None,
        viewport: tuple[int, int] | None = None,
    ):
        """cdp_endpoint: attach to a running Chrome (lesson 24) instead of starting one.
        approve_site: asked once for each new host before the browser goes there; None = all.
        confirm_action: asked before each click on a risky element (lesson 26); None = refuse.
        trace_path: write a Playwright trace (actions, screenshots, DOM) there on close.
        viewport: (width, height) of the page; None = Playwright's 1280 x 720 (lesson 36)."""
        self.allow, self.resolve, self.headless = set(allow), resolve, headless
        self.cdp_endpoint, self.approve_site = cdp_endpoint, approve_site
        self.confirm_action, self.trace_path = confirm_action, trace_path
        self.viewport: ViewportSize | None = (
            {"width": viewport[0], "height": viewport[1]} if viewport else None
        )
        self.actions = 0  # open, click and type done so far: a new count = a new page to show
        self.approved: set[str] = set()
        self.refused: set[str] = set()  # a "no" is kept, so the person is not asked again
        self.blocked: list[str] = []  # requests that the guard stopped since the last snapshot
        self._worker = ThreadPoolExecutor(max_workers=1, thread_name_prefix="browser")
        self._pw: Any = None
        self._page: Any = None

    @property
    def running(self) -> bool:
        """True from the first call that starts Chromium until stop() or close()."""
        return self._pw is not None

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

    def _run[T](self, fn: Callable[[], T]) -> T:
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
                context = browser.new_context(viewport=self.viewport)  # None = the default size
                context.route("**/*", self._guard)  # also covers pages that open in a new tab
                if self.trace_path:
                    # Only in our own browser: in the person's browser it would record their tabs.
                    context.tracing.start(screenshots=True, snapshots=True)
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
        self.actions += 1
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

    @staticmethod
    def _risky_name(element: Any) -> str | None:
        """The risky line of the element's text, or None. All the text inside counts (a click on a
        parent lands on what is at its center), but only the risky line is shown: the whole text
        of a page can hold a card number."""
        name = element.evaluate(
            "e => (e.getAttribute('aria-label') || e.innerText || e.value || '').trim()"
        )
        if not _RISKY.search(name):
            return None
        return next(line for line in name.splitlines() if _RISKY.search(line)).strip()[:60]

    def risky(self, ref: str) -> str | None:
        """The name that makes a click on this ref risky, or None (also for a bad ref: the click
        itself then gives the error). For an approval step before the click (lesson 36)."""

        def go() -> str | None:
            try:
                return self._risky_name(self._locate(ref))
            except ValueError:
                return None

        return self._run(go)

    def click(self, ref: str) -> str:
        def go() -> str:
            element = self._locate(ref)
            name = self._risky_name(element)
            if name is not None:
                if self.confirm_action is None:
                    raise PermissionError(f"clicking {name!r} needs the person's approval")
                if not self.confirm_action(name):
                    raise PermissionError(f"the person said no to clicking {name!r}")
            element.click()
            self._settle()
            return self._snapshot()

        return self._run(go)

    def screenshot(self, quality: int = config.SCREENSHOT_QUALITY) -> tuple[str, bytes]:
        """(the URL, a JPEG of what the page shows now): the viewport, not the whole page."""

        def go() -> tuple[str, bytes]:
            page = self._page_now()
            return page.url, page.screenshot(type="jpeg", quality=quality)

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

    def stop(self) -> None:
        """Stops Chromium and keeps the Browser: the next call starts a new page (lesson 37's
        idle browsers). A stop with no page does nothing."""

        def go() -> str:
            if self._pw is not None:
                if self.cdp_endpoint and self._page is not None:
                    self._page.close()  # only our page; the person's browser keeps running
                elif self.trace_path and self._page is not None:
                    self._page.context.tracing.stop(path=str(self.trace_path))
                self._pw.stop()  # a launched browser stops; an attached one is only disconnected
                self._pw = self._page = None
            return ""

        self._run(go)

    def close(self) -> None:
        self.stop()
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
