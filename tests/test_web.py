import httpx
import pytest

from agentkit.tools.web import BlockedURLError, check_url, fetch, make_web_tools

PUBLIC = {"shop.example": ["93.184.216.34"], "wiki.example": ["93.184.216.35"]}


def resolve(host: str) -> list[str]:
    """A fake DNS: known test hosts, plus the private addresses an attacker would use."""
    private = {"localhost": ["127.0.0.1"], "metadata.example": ["169.254.169.254"],
               "intranet.example": ["10.0.0.5"], "v6.example": ["::1"]}  # fmt: skip
    return {**PUBLIC, **private}[host]


def client(routes: dict[str, httpx.Response]) -> httpx.Client:
    def handle(request: httpx.Request) -> httpx.Response:
        # Match the full URL, or the URL with no query string (the search API has one).
        for url in (str(request.url), str(request.url.copy_with(query=None))):
            if url in routes:
                return routes[url]
        return httpx.Response(404, text="not found")

    return httpx.Client(transport=httpx.MockTransport(handle))


HTML = (
    "<html><body><article><h1>Bikes</h1><p>The Volt Commuter is an e-bike with a range of "
    "80 km on one charge.</p></article></body></html>"
)


@pytest.mark.parametrize(
    "url",
    [
        "http://localhost/admin",
        "http://metadata.example/latest/meta-data/",
        "http://intranet.example/",
        "http://v6.example/",
        "file:///etc/passwd",
        "ftp://shop.example/x",
    ],
)
def test_check_url_refuses_local_private_and_non_web_urls(url):
    with pytest.raises(BlockedURLError):
        check_url(url, resolve)


def test_check_url_allows_a_public_https_url():
    check_url("https://shop.example/page", resolve)


def test_fetch_returns_the_main_text_of_a_page():
    page = httpx.Response(200, text=HTML, headers={"content-type": "text/html"})
    final, text = fetch(
        "https://shop.example/bike", client({"https://shop.example/bike": page}), resolve
    )
    assert final == "https://shop.example/bike"
    assert "range of 80 km" in text


def test_fetch_checks_every_redirect_and_refuses_one_to_a_private_address():
    hop = httpx.Response(302, headers={"location": "http://metadata.example/latest/meta-data/"})
    with pytest.raises(BlockedURLError, match="169.254.169.254"):
        fetch("https://shop.example/go", client({"https://shop.example/go": hop}), resolve)


def test_fetch_follows_a_safe_redirect():
    hop = httpx.Response(301, headers={"location": "https://wiki.example/bike"})
    page = httpx.Response(200, text=HTML, headers={"content-type": "text/html"})
    routes = {"https://shop.example/old": hop, "https://wiki.example/bike": page}
    final, _ = fetch("https://shop.example/old", client(routes), resolve)
    assert final == "https://wiki.example/bike"


def test_fetch_refuses_a_page_that_is_not_text():
    image = httpx.Response(200, content=b"\x89PNG", headers={"content-type": "image/png"})
    with pytest.raises(ValueError, match="image/png"):
        fetch("https://shop.example/a.png", client({"https://shop.example/a.png": image}), resolve)


def test_fetch_refuses_too_many_redirects():
    hop = "https://shop.example/{}"
    routes = {
        hop.format(i): httpx.Response(302, headers={"location": hop.format(i + 1)})
        for i in range(10)
    }
    with pytest.raises(ValueError, match="too many redirects"):
        fetch("https://shop.example/0", client(routes), resolve)


def test_search_tool_lists_titles_urls_and_snippets():
    api = "https://en.wikipedia.org/w/api.php"
    body = {
        "query": {
            "search": [{"title": "Volt Commuter", "snippet": 'An <span class="m">e-bike</span>'}]
        }
    }
    search = client({api: httpx.Response(200, json=body)})
    tools = {t.name: t for t in make_web_tools(client({}), resolve, search_client=search)}
    out = tools["web_search"].invoke({"query": "volt"})
    assert out == "1. Volt Commuter\n   https://en.wikipedia.org/wiki/Volt_Commuter\n   An e-bike"


def test_fetch_page_says_so_when_a_page_has_no_readable_text():
    # A JavaScript page gives no text with no browser. The first version returned only the URL,
    # and the model fetched the same page 8 times until the call limit stopped it.
    empty = httpx.Response(200, text="<html><body><div id='app'></div></body></html>",
                           headers={"content-type": "text/html"})  # fmt: skip
    tools = {
        t.name: t for t in make_web_tools(client({"https://shop.example/app": empty}), resolve)
    }
    out = tools["fetch_page"].invoke({"url": "https://shop.example/app"})
    assert "no readable text" in out and "do not fetch it again" in out


def test_web_search_reports_an_api_error_instead_of_a_bare_key_error():
    # Live, one search came back with no "query" key, and the model saw only "Error: 'query'".
    api = "https://en.wikipedia.org/w/api.php"
    body = {"error": {"code": "ratelimited", "info": "You've exceeded your rate limit."}}
    search = client({api: httpx.Response(200, json=body)})
    tools = {t.name: t for t in make_web_tools(client({}), resolve, search_client=search)}
    with pytest.raises(ValueError, match="search failed: You've exceeded your rate limit"):
        tools["web_search"].invoke({"query": "volt"})


def test_check_url_allows_a_local_host_only_when_it_is_named_in_allow():
    # The browser lesson's practice site runs on 127.0.0.1. It must be allowed on purpose.
    with pytest.raises(BlockedURLError):
        check_url("http://localhost:8000/", resolve)
    check_url("http://localhost:8000/", resolve, allow={"localhost:8000"})
    with pytest.raises(BlockedURLError):  # another port on the same host is still blocked
        check_url("http://localhost:8765/mcp", resolve, allow={"localhost:8000"})
