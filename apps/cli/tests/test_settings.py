import json

import pytest

from agent_cli.settings import load_policy, save_always
from agentkit import config


def test_with_no_settings_file_the_default_rules_apply(tmp_path):
    policy = load_policy(tmp_path)
    assert policy.decide("read_file", {}) == "allow"
    assert policy.decide("write_file", {}) == "ask"


def test_always_is_saved_and_loaded_again(tmp_path):
    save_always(tmp_path, "write_file", {"path": "a.txt"})
    save_always(tmp_path, "run_command", {"command": "uv run pytest -q"})
    policy = load_policy(tmp_path)
    assert policy.decide("write_file", {}) == "allow"
    assert policy.decide("run_command", {"command": "uv run pytest -q"}) == "allow"
    # Only the exact command: a longer one that starts the same way still asks.
    assert policy.decide("run_command", {"command": "uv run pytest -q; rm x"}) == "ask"


def test_save_keeps_other_settings_and_does_not_repeat_a_rule(tmp_path):
    path = tmp_path / config.CLI_SETTINGS_PATH
    path.parent.mkdir()
    path.write_text(json.dumps({"theme": "mocha"}), encoding="utf-8")
    save_always(tmp_path, "edit_file", {})
    save_always(tmp_path, "edit_file", {})
    data = json.loads(path.read_text(encoding="utf-8"))
    assert data == {"theme": "mocha", "permissions": {"allow_tools": ["edit_file"]}}


def test_a_broken_settings_file_gives_a_clear_error(tmp_path):
    path = tmp_path / config.CLI_SETTINGS_PATH
    path.parent.mkdir()
    path.write_text("{not json", encoding="utf-8")
    with pytest.raises(ValueError, match="settings.json: not valid JSON"):
        load_policy(tmp_path)


def test_a_denied_command_stays_denied_even_if_saved(tmp_path):
    save_always(tmp_path, "run_command", {"command": "sudo whoami"})
    assert load_policy(tmp_path).decide("run_command", {"command": "sudo whoami"}) == "deny"
