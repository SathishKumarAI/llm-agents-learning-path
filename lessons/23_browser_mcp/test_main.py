import importlib.util
from pathlib import Path

from agentkit.mcp import load_mcp_config

# Lessons are folders, not packages, so load main.py by its path.
_spec = importlib.util.spec_from_file_location("lesson23_main", Path(__file__).with_name("main.py"))
assert _spec and _spec.loader
lesson = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(lesson)

ENV = {"SITE_ORIGIN": "http://127.0.0.1:9999"}


def args(name: str) -> list[str]:
    return load_mcp_config(lesson.CONFIG, env=ENV)[name]["args"]


def test_both_browser_servers_run_headless_with_a_throwaway_profile():
    # Both servers default to a visible browser with a profile saved on disk.
    for name in ("playwright", "devtools"):
        assert "--headless" in args(name) and "--isolated" in args(name), name


def test_the_devtools_server_sends_no_usage_data_to_google():
    assert {"--no-usage-statistics", "--no-performance-crux"} <= set(args("devtools"))


def test_playwright_may_only_request_the_practice_site():
    playwright = args("playwright")
    assert playwright[playwright.index("--allowed-origins") + 1] == "http://127.0.0.1:9999"


def test_the_server_versions_are_pinned():
    assert "@playwright/mcp@0.0.88" in args("playwright")
    assert "chrome-devtools-mcp@1.17.0" in args("devtools")


def test_the_score_checks_both_facts():
    assert lesson.score("Volt Cargo: 3150. Order 13: Out for delivery") == "price True, status True"
    assert lesson.score("I could not find it") == "price False, status False"
