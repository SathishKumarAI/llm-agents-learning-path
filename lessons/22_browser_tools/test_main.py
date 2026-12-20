import importlib.util
from pathlib import Path
from urllib.parse import urlsplit

from agentkit.practice_site import serve
from agentkit.tools.browser import Browser

# Lessons are folders, not packages, so load main.py by its path.
_spec = importlib.util.spec_from_file_location("lesson22_main", Path(__file__).with_name("main.py"))
assert _spec and _spec.loader
lesson = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(lesson)


def test_compare_shows_that_only_the_browser_sees_the_javascript_table(capsys):
    with serve() as site:
        browser = Browser(allow={urlsplit(site).netloc})
        try:
            lesson.compare(site, browser)
        finally:
            browser.close()
    out = capsys.readouterr().out
    assert "plain GET text has 'Volt Cargo': False" in out
    assert "has 'Volt Cargo': True" in out


def test_the_order_form_answers_after_enter(tmp_path):
    with serve() as site:
        browser = Browser(allow={urlsplit(site).netloc})
        try:
            page = browser.open(f"{site}/order-status.html")
            box = next(line for line in page.splitlines() if 'textbox "Order number"' in line)
            ref = box.split("[ref=")[1].split("]")[0]
            out = browser.type(ref, "13", submit=True)
        finally:
            browser.close()
    assert "Order 13: Out for delivery" in out


def test_the_task_names_the_site():
    assert "{site}/index.html" in lesson.TASK
