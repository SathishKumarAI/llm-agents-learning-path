import asyncio
import sys
import time
from pathlib import Path

import pytest

from agentkit.agent import build_agent
from agentkit.mcp import mcp_tools
from agentkit.testing import fake_model, tool_call

SERVER = Path(__file__).with_name("fixtures") / "echo_server.py"
CONNECTIONS = {"echo": {"command": sys.executable, "args": [str(SERVER)], "transport": "stdio"}}


def run(coro):
    return asyncio.run(coro)


def test_mcp_tools_loads_the_server_tools_with_the_server_name_in_front():
    async def names():
        async with mcp_tools(CONNECTIONS) as tools:
            return sorted(t.name for t in tools)

    assert run(names()) == ["echo_echo", "echo_fail"]


def test_a_tool_call_returns_the_server_result():
    async def call():
        async with mcp_tools(CONNECTIONS) as tools:
            return await next(t for t in tools if t.name == "echo_echo").ainvoke({"text": "hi"})

    assert "hi" in str(run(call()))


def test_calls_reuse_one_open_session_so_they_are_fast():
    async def timed():
        async with mcp_tools(CONNECTIONS) as tools:
            echo = next(t for t in tools if t.name == "echo_echo")
            await echo.ainvoke({"text": "warm"})
            start = time.perf_counter()
            for _ in range(5):
                await echo.ainvoke({"text": "x"})
            return (time.perf_counter() - start) / 5

    # A new session for each call starts a process: about 0.8 s measured. An open one: ms.
    assert run(timed()) < 0.2


def test_an_agent_can_use_mcp_tools_with_ainvoke():
    async def ask():
        async with mcp_tools(CONNECTIONS) as tools:
            agent = build_agent(fake_model(tool_call("echo_echo", {"text": "pong"}), "ok"), tools)
            result = await agent.ainvoke({"messages": [("user", "ping")]})
            return result["messages"][2].content

    assert "pong" in str(run(ask()))


def test_a_server_error_goes_back_to_the_model_as_a_tool_message():
    async def ask():
        async with mcp_tools(CONNECTIONS) as tools:
            agent = build_agent(fake_model(tool_call("echo_fail", {"reason": "boom"}), "ok"), tools)
            result = await agent.ainvoke({"messages": [("user", "go")]})
            return result["messages"][2]

    message = run(ask())
    assert "boom" in str(message.content)


def test_a_server_that_does_not_start_raises_a_clear_error():
    broken = {"bad": {"command": sys.executable, "args": ["no_such_file.py"], "transport": "stdio"}}

    async def open_it():
        async with mcp_tools(broken):
            pass

    with pytest.raises(Exception):  # noqa: B017 - the adapters raise different types by OS
        run(open_it())
