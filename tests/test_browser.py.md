# `tests/test_browser.py`

## What this file does
It runs the `Browser` in real headless Chromium against the practice site: a snapshot with refs, a
JavaScript table, type and click, wrong and missing refs, a refused URL, a page request to a private
address, the tools, a click on a link, and refs after a navigation.

## Why it exists
A browser has many moving parts (a process, a page, scripts, refs). Only a real browser can test
them. CI installs Chromium for that (`playwright install --with-deps chromium`).

## Block by block

### Block 1: one site for the whole file

```python
@pytest.fixture(scope="module")
def site():
    with serve() as base:
        yield base
```

- **Why `scope="module"`:** one local server for all tests in the file. A new browser for each test
  keeps the tests apart.

### Block 2: a page that attacks

```python
(tmp_path / "trap.html").write_text(
    '<h1>Trap</h1><img src="http://169.254.169.254/latest/meta-data/x.png">', encoding="utf-8"
)
```

- **What:** a page that asks for the cloud metadata address by itself, with no agent action.
- **Check:** the snapshot lists it under "Blocked requests".

### Block 3: refs after a navigation

```python
out = browser.click(products)
assert re.search(r"\[ref=f\d+e\d+\]", out)
with pytest.raises(ValueError, match="take a new snapshot"):
    browser.click(products)  # the ref was from the old page
```

- **What:** the new page has `f`-prefixed refs, and the old ref fails with a clear message.

### Block 4: the live view frame (lesson 36)

```python
at = jpeg.index(b"\xff\xc0")
assert int.from_bytes(jpeg[at + 5 : at + 7]) == 300
assert int.from_bytes(jpeg[at + 7 : at + 9]) == 400
```

- **What:** the screenshot is a JPEG of the viewport that the Browser got. The height and width
  are in the JPEG's SOF0 block. No image package is needed to read them.
- **Why `actions == 1`:** an open is an action, a snapshot is not. The web app's live view sends a
  frame only for a new action.

## Try it

1. In `browser.py`, remove `context.route(...)`. Check: the trap test fails.
