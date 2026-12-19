"""A shell tool: run one command in the project folder, with a timeout and an output limit.

Owns: running a command and shaping its result for the model.
Does not own: deciding if a command is allowed (lesson 09 adds approval and a deny list).
"""

import os
import signal
import subprocess
import sys
from pathlib import Path

from langchain_core.tools import BaseTool, tool

from agentkit import config


def _kill_tree(process: subprocess.Popen) -> None:
    """Stop the shell and every process it started."""
    if sys.platform == "win32":
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(process.pid)], capture_output=True)
    else:
        os.killpg(process.pid, signal.SIGKILL)


def run_command(command: str, cwd: Path, timeout_s: int = config.SHELL_TIMEOUT_S) -> str:
    """Run the command. Return "exit N" and the output, cut to MAX_TOOL_OUTPUT_CHARS."""
    windows = sys.platform == "win32"
    with subprocess.Popen(
        command,
        shell=True,  # the model writes shell syntax (pipes, &&); Windows runs cmd.exe
        cwd=cwd,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace",
        # Own process group, so a timeout can stop the command and not only the shell around it.
        start_new_session=not windows,
        creationflags=subprocess.CREATE_NEW_PROCESS_GROUP if windows else 0,
    ) as process:
        try:
            stdout, stderr = process.communicate(timeout=timeout_s)
        except subprocess.TimeoutExpired:
            _kill_tree(process)
            process.communicate()
            return f"timeout: the command ran for more than {timeout_s} s and was stopped"
    text = f"exit {process.returncode}\n{stdout}{stderr}"
    limit = config.MAX_TOOL_OUTPUT_CHARS
    return text if len(text) <= limit else text[:limit] + f"\n... cut at {limit} characters"


def make_shell_tool(root: Path) -> BaseTool:
    """Build the run_command tool for one project folder."""

    @tool
    def run_command_tool(command: str) -> str:
        """Run a shell command in the project folder. Returns the exit code and the output."""
        return run_command(command, root)

    run_command_tool.name = "run_command"
    return run_command_tool
