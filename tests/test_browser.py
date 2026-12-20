import re
from urllib.parse import urlsplit

import pytest

from agentkit.practice_site import serve
from agentkit.tools.browser import Browser, make_browser_tools
from agentkit.tools.web import BlockedURLError


@pytest.fixture(scope="module")
def site():
    with serve() as base:
        yield base


@pytest.fixture
def browser(site):
    b = Browser(allow={urlsplit(site).netloc})
    yield b
    b.close()


def ref_of(snapshot: str, text: str) -> str:
    """The [ref=eN] on the snapshot line that contains `text`."""
    line = next(line for line in snapshot.splitlines() if text in line)
    found = re.search(r"\[ref=(e\d+)\]", line)
    assert found, line
    return found.group(1)


def test_open_shows_a_snapshot_with_refs(browser, site):
    out = browser.open(f"{site}/index.html")
    assert out.startswith(f"URL: {site}/index.html\nTitle: Brightwater Bikes")
    assert 'link "Products"' in out and "[ref=e" in out


def test_the_browser_sees_text_that_javascript_writes(browser, site):
    out = browser.open(f"{site}/products.html")
    assert "Volt Cargo" in out and "3150" in out


def test_type_and_click_use_refs_and_return_the_new_snapshot(browser, site):
    page = browser.open(f"{site}/order-status.html")
    browser.type(ref_of(page, 'textbox "Order number"'), "13")
    out = browser.click(ref_of(page, 'button "Check status"'))
    assert "Order 13: Out for delivery" in out


def test_a_ref_that_is_not_on_the_page_asks_for_a_new_snapshot(browser, site):
    browser.open(f"{site}/index.html")
    with pytest.raises(ValueError, match="take a new snapshot"):
        browser.click("e999")


def test_a_ref_in_the_wrong_form_is_refused(browser, site):
    browser.open(f"{site}/index.html")
    with pytest.raises(ValueError, match="like e12"):
        browser.click("#check")


def test_open_refuses_a_private_address(browser):
    with pytest.raises(BlockedURLError):
        browser.open("http://169.254.169.254/latest/meta-data/")


def test_a_request_from_the_page_to_a_private_address_is_blocked(site, tmp_path):
    (tmp_path / "trap.html").write_text(
        '<h1>Trap</h1><img src="http://169.254.169.254/latest/meta-data/x.png">', encoding="utf-8"
    )
    with serve(tmp_path) as trap_site:
        b = Browser(allow={urlsplit(trap_site).netloc})
        try:
            out = b.open(f"{trap_site}/trap.html")
        finally:
            b.close()
    assert "Blocked requests: http://169.254.169.254/latest/meta-data/x.png" in out


def test_the_tools_share_one_browser(site):
    b = Browser(allow={urlsplit(site).netloc})
    try:
        tools = {t.name: t for t in make_browser_tools(b)}
        assert sorted(tools) == [
            "browser_click",
            "browser_open",
            "browser_snapshot",
            "browser_type",
        ]
        tools["browser_open"].invoke({"url": f"{site}/index.html"})
        assert "Brightwater Bikes" in tools["browser_snapshot"].invoke({})
    finally:
        b.close()


def test_a_click_on_a_link_returns_the_snapshot_of_the_new_page(browser, site):
    # Live, the model clicked "Products" twice: the snapshot after the click did not show the
    # products. The snapshot must wait for the new page and its scripts.
    page = browser.open(f"{site}/index.html")
    out = browser.click(ref_of(page, 'link "Products"'))
    assert out.startswith(f"URL: {site}/products.html")
    assert "Volt Cargo" in out


def test_refs_change_after_a_navigation_so_an_old_ref_asks_for_a_new_snapshot(browser, site):
    # Measured: after a navigation, Playwright gives refs a frame prefix (f1e3, f1e4, ...).
    page = browser.open(f"{site}/index.html")
    products = ref_of(page, 'link "Products"')
    out = browser.click(products)
    assert re.search(r"\[ref=f\d+e\d+\]", out)
    with pytest.raises(ValueError, match="take a new snapshot"):
        browser.click(products)  # the ref was from the old page


def test_a_screenshot_is_a_jpeg_of_the_viewport_and_actions_are_counted(site):
    b = Browser(allow={urlsplit(site).netloc}, viewport=(400, 300))
    try:
        assert b.actions == 0
        b.open(f"{site}/index.html")
        b.snapshot()  # reads only: not an action
        url, jpeg = b.screenshot(quality=40)
        assert b.actions == 1
    finally:
        b.close()
    assert url == f"{site}/index.html" and jpeg[:3] == b"\xff\xd8\xff"
    # A JPEG's SOF0 block holds the height and width, each in 2 bytes.
    at = jpeg.index(b"\xff\xc0")
    assert int.from_bytes(jpeg[at + 5 : at + 7]) == 300
    assert int.from_bytes(jpeg[at + 7 : at + 9]) == 400
