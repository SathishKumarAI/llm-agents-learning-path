from urllib.parse import urlsplit

import pytest
from langchain.agents.middleware import PIIMiddleware

from agentkit.agent import build_agent
from agentkit.practice_site import serve
from agentkit.testing import fake_model, tool_call
from agentkit.tools.browser import Browser, make_browser_tools


@pytest.fixture(scope="module")
def site():
    with serve() as base:
        yield base


def ref(snapshot: str, text: str) -> str:
    line = next(line for line in snapshot.splitlines() if text in line)
    return line.split("[ref=")[1].split("]")[0]


def test_a_risky_click_asks_the_person_and_a_no_stops_it(site):
    asked: list[str] = []
    b = Browser(allow={urlsplit(site).netloc}, confirm_action=lambda n: asked.append(n) or False)
    try:
        page = b.open(f"{site}/checkout.html")
        with pytest.raises(PermissionError, match="said no to clicking 'Buy now'"):
            b.click(ref(page, 'button "Buy now"'))
        assert "Order placed" not in b.snapshot()
    finally:
        b.close()
    assert asked == ["Buy now"]


def test_a_risky_click_is_refused_when_no_one_can_be_asked(site):
    b = Browser(allow={urlsplit(site).netloc})
    try:
        page = b.open(f"{site}/checkout.html")
        with pytest.raises(PermissionError, match="needs the person's approval"):
            b.click(ref(page, 'button "Buy now"'))
    finally:
        b.close()


def test_a_normal_click_needs_no_question(site):
    b = Browser(allow={urlsplit(site).netloc}, confirm_action=lambda n: False)
    try:
        page = b.open(f"{site}/checkout.html")
        assert "Saved for later" in b.click(ref(page, 'button "Save for later"'))
    finally:
        b.close()


def test_a_trace_file_is_written_on_close(site, tmp_path):
    trace = tmp_path / "trace.zip"
    b = Browser(allow={urlsplit(site).netloc}, trace_path=trace)
    try:
        b.open(f"{site}/index.html")
    finally:
        b.close()
    assert trace.is_file() and trace.stat().st_size > 1000


def test_pii_middleware_masks_the_card_and_email_before_the_model_sees_them(site):
    b = Browser(allow={urlsplit(site).netloc})
    try:
        model = fake_model(tool_call("browser_open", {"url": f"{site}/checkout.html"}), "ok")
        pii = [
            PIIMiddleware("credit_card", strategy="mask", apply_to_tool_results=True),
            PIIMiddleware("email", strategy="redact", apply_to_tool_results=True),
        ]
        agent = build_agent(model, make_browser_tools(b), middleware=pii)
        agent.invoke({"messages": [("user", "check out")]})
    finally:
        b.close()
    seen = str(model.calls[1][-1].content)  # the tool result as the model got it
    assert "4111 1111 1111 1111" not in seen and "ada.rao@example.com" not in seen
    assert "Volt Cargo" in seen  # the rest of the page is still there


def test_a_click_on_a_parent_of_a_risky_button_asks_and_shows_only_a_short_name(site):
    # Found live: llama3.1:8b clicked the page's whole container. A click lands at the center, so
    # the rule checks all the text inside; the question must not show the whole page (card number).
    asked: list[str] = []
    b = Browser(allow={urlsplit(site).netloc}, confirm_action=lambda n: asked.append(n) or False)
    try:
        page = b.open(f"{site}/checkout.html")
        with pytest.raises(PermissionError):
            b.click(ref(page, "generic"))
    finally:
        b.close()
    assert asked and len(asked[0]) <= 61 and "4111" not in asked[0]


def test_risky_names_the_risky_button_and_none_for_a_safe_or_bad_ref(site):
    b = Browser(allow={urlsplit(site).netloc})
    try:
        page = b.open(f"{site}/checkout.html")
        assert b.risky(ref(page, 'button "Buy now"')) == "Buy now"
        assert b.risky(ref(page, 'button "Save for later"')) is None
        assert b.risky("e999") is None and b.risky("not a ref") is None
    finally:
        b.close()
