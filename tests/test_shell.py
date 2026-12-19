import sys
import time
from pathlib import Path

from agentkit.tools.shell import make_shell_tool, run_command

PY = f'"{sys.executable}"'


def test_run_command_returns_the_exit_code_and_the_output(tmp_path: Path):
    out = run_command(f'{PY} -c "print(42)"', tmp_path)
    assert out.startswith("exit 0\n")
    assert "42" in out


def test_run_command_reports_a_failing_exit_code_and_stderr(tmp_path: Path):
    out = run_command(f"{PY} -c \"import sys; sys.exit('bad input')\"", tmp_path)
    assert out.startswith("exit 1\n")
    assert "bad input" in out


def test_run_command_runs_in_the_project_folder(tmp_path: Path):
    (tmp_path / "marker.txt").write_text("x", encoding="utf-8")
    out = run_command(f"{PY} -c \"import os; print(os.listdir('.'))\"", tmp_path)
    assert "marker.txt" in out


def test_run_command_stops_a_command_at_the_timeout(tmp_path: Path):
    start = time.perf_counter()
    out = run_command(f'{PY} -c "import time; time.sleep(10)"', tmp_path, timeout_s=1)
    assert out == "timeout: the command ran for more than 1 s and was stopped"
    # The command runs under a shell. Killing only the shell leaves the command running.
    assert time.perf_counter() - start < 5


def test_run_command_cuts_very_long_output(tmp_path: Path):
    out = run_command(f"{PY} -c \"print('x' * 50000)\"", tmp_path)
    assert len(out) < 11_000
    assert out.endswith("cut at 10000 characters")


def test_make_shell_tool_is_named_run_command(tmp_path: Path):
    assert make_shell_tool(tmp_path).name == "run_command"
