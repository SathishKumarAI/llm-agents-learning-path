"""The web agent's browser: the allowed sites, the risky-click question, and the live view frames.

Owns: LiveBrowser (one Browser for the server, ask_on_click() for the approval flow, frame()).
Does not own: the browser itself and its rules (agentkit.tools.browser) or the SSE (sse.py).
"""

import asyncio
import base64
from collections.abc import Collection
from typing import Any
from urllib.parse import urlsplit

from agentkit import config
from agentkit.tools.browser import Browser


class LiveBrowser:
    """A risky click goes through the API's approval flow: ask_on_click() makes the call pause,
    and the Browser lets the click run only if that question was asked."""

    def __init__(self, sites: Collection[str] = config.WEB_BROWSER_SITES) -> None:
        self.sites = list(sites)
        hosts = {urlsplit(f"//{site}").hostname for site in self.sites}
        self._asked: set[str] = set()
        # shortcut: one page for the whole server. Lesson 37 added users, and they share this page
        # and its live view. With more than one user, make one Browser for each user or thread.
        self.browser = Browser(
            allow=self.sites,  # these may be local, like the practice site on 127.0.0.1
            approve_site=lambda host: host in hosts,  # and no other site at all
            confirm_action=self._was_asked,
            viewport=config.BROWSER_VIEWPORT,
        )
        self._shown = 0  # the browser's action count at the last frame

    def ask_on_click(self, args: dict[str, Any]) -> str | None:
        """For Policy.ask_if: a question pauses the call for the person's yes; None runs it. It
        runs again on the resume, on the same page, so it gives the same answer."""
        name = self.browser.risky(str(args.get("ref", "")))
        if name is None:
            return None
        self._asked.add(name)
        return f"Click {name!r} in the browser? It can buy, pay, send or delete."

    def _was_asked(self, name: str) -> bool:
        """The Browser's confirm_action: the person said yes if the click got past the pause.
        A risky click that the check did not see (the page changed) is refused."""
        if name not in self._asked:
            return False
        self._asked.discard(name)
        return True

    async def frame(self) -> dict[str, str] | None:
        """A screenshot event after a new browser action, else None. The frame is extra: if it
        fails, the turn goes on without it."""
        if self.browser.actions == self._shown:
            return None
        self._shown = self.browser.actions
        try:
            url, jpeg = await asyncio.to_thread(self.browser.screenshot)
        except Exception:
            return None
        data = base64.b64encode(jpeg).decode("ascii")
        return {"type": "screenshot", "url": url, "data": data}

    def close(self) -> None:
        self.browser.close()
