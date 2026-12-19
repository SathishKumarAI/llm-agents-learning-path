import json
from pathlib import Path

import pytest

from agentkit.mcp import load_mcp_config


def write(tmp_path: Path, servers: dict) -> Path:
    path = tmp_path / ".mcp.json"
    path.write_text(json.dumps({"mcpServers": servers}), encoding="utf-8")
    return path


def test_a_command_entry_becomes_a_stdio_connection_run_from_the_config_folder(tmp_path):
    path = write(tmp_path, {"shop": {"command": "uv", "args": ["run", "python", "s.py"]}})
    assert load_mcp_config(path) == {
        "shop": {
            "transport": "stdio",
            "command": "uv",
            "args": ["run", "python", "s.py"],
            "env": {},
            "cwd": str(tmp_path),
        }
    }


@pytest.mark.parametrize("kind", [None, "http", "streamable-http"])
def test_a_url_entry_becomes_a_streamable_http_connection(tmp_path, kind):
    entry = {"url": "http://127.0.0.1:8765/mcp", **({"type": kind} if kind else {})}
    loaded = load_mcp_config(write(tmp_path, {"shop": entry}))
    assert loaded["shop"] == {
        "transport": "streamable_http",
        "url": "http://127.0.0.1:8765/mcp",
        "headers": {},
    }


def test_variables_in_strings_come_from_the_environment(tmp_path):
    entry = {"url": "https://x.example/mcp", "headers": {"Authorization": "Bearer ${TOKEN}"}}
    loaded = load_mcp_config(write(tmp_path, {"gh": entry}), env={"TOKEN": "abc"})
    assert loaded["gh"]["headers"] == {"Authorization": "Bearer abc"}


def test_a_missing_variable_names_the_variable_and_the_server_but_no_value(tmp_path):
    entry = {"command": "x", "env": {"KEY": "${SECRET_KEY}"}}
    with pytest.raises(KeyError, match="SECRET_KEY.*server 'gh'"):
        load_mcp_config(write(tmp_path, {"gh": entry}), env={})


def test_a_variable_with_a_default_uses_it_when_unset(tmp_path):
    entry = {"command": "x", "args": ["--port=${PORT:-8765}"]}
    assert load_mcp_config(write(tmp_path, {"s": entry}), env={})["s"]["args"] == ["--port=8765"]


def test_an_entry_with_no_command_and_no_url_is_refused(tmp_path):
    with pytest.raises(ValueError, match="server 'bad' needs a command or a url"):
        load_mcp_config(write(tmp_path, {"bad": {"args": ["x"]}}))


def test_an_unknown_type_is_refused(tmp_path):
    with pytest.raises(ValueError, match="type 'ws'"):
        load_mcp_config(write(tmp_path, {"s": {"type": "ws", "url": "ws://x"}}))


def test_cwd_can_be_set_by_the_caller(tmp_path):
    path = write(tmp_path, {"s": {"command": "x"}})
    assert load_mcp_config(path, cwd=Path("/repo"))["s"]["cwd"] == str(Path("/repo"))
