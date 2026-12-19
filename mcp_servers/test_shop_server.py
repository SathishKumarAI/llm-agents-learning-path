import asyncio
import socket
import subprocess
import sys
import time
from pathlib import Path

import httpx
import pytest
from langchain_mcp_adapters.client import MultiServerMCPClient
from mcp.shared.exceptions import McpError

SERVER = Path(__file__).with_name("shop_server.py")
STDIO = {"shop": {"command": sys.executable, "args": [str(SERVER)], "transport": "stdio"}}


def with_session(connections: dict, work):
    async def go():
        async with MultiServerMCPClient(connections).session("shop") as session:  # type: ignore[arg-type]
            return await work(session)

    return asyncio.run(go())


def test_the_tools_are_listed_and_marked_read_only():
    async def work(s):
        return {t.name: t.annotations.readOnlyHint for t in (await s.list_tools()).tools}

    assert with_session(STDIO, work) == {"list_tables": True, "query": True}


def test_query_answers_a_select():
    async def work(s):
        return (await s.call_tool("query", {"sql": "SELECT COUNT(*) AS n FROM orders"})).content

    assert with_session(STDIO, work)[0].text.endswith("| 15 |")


def test_query_refuses_a_delete_through_mcp():
    async def work(s):
        return await s.call_tool("query", {"sql": "DELETE FROM orders"})

    result = with_session(STDIO, work)
    assert result.isError and "read-only" in result.content[0].text


def test_the_handbook_pages_are_resources():
    async def work(s):
        index = (await s.read_resource("handbook://index")).contents[0].text
        page = (await s.read_resource("handbook://returns")).contents[0].text
        return index, page

    index, page = with_session(STDIO, work)
    assert "returns" in index.split() and page.startswith("# Returns and refunds")


@pytest.mark.parametrize("name", ["README", "..%2F..%2Fpyproject", "nope"])
def test_a_resource_name_that_is_not_a_page_is_refused(name):
    async def work(s):
        # Catch inside the session: outside, the session's task group wraps it in an ExceptionGroup.
        try:
            await s.read_resource(f"handbook://{name}")
        except McpError as error:
            return str(error)
        return "read"

    assert "no handbook page" in with_session(STDIO, work)


def test_the_prompt_puts_the_question_in_the_template():
    async def work(s):
        return (await s.get_prompt("answer_customer", {"question": "Q?"})).messages[0].content.text

    assert with_session(STDIO, work).endswith("Customer question: Q?")


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def test_the_server_also_works_over_http():
    port = free_port()
    process = subprocess.Popen(
        [sys.executable, str(SERVER), "--transport", "http", "--port", str(port)],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        url = f"http://127.0.0.1:{port}/mcp"
        for _ in range(100):  # wait up to 10 s for the server to listen
            try:
                httpx.get(url, timeout=0.2)
                break
            except httpx.TransportError:
                time.sleep(0.1)

        async def work(s):
            return sorted(t.name for t in (await s.list_tools()).tools)

        http = {"shop": {"url": url, "transport": "streamable_http"}}
        assert with_session(http, work) == ["list_tables", "query"]
    finally:
        process.terminate()
        process.wait(timeout=10)
