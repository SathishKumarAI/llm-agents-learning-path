# `lessons/22_browser_tools/test_main.py`

## What this file does
It checks that only the browser sees the JavaScript table, that the order form answers after Enter,
and that the task names the site.

## Why it exists
The form test is the bug from the first live run as a test: Enter in the field must submit the form.

## Block by block

### Block 1: find a ref by its text

```python
box = next(line for line in page.splitlines() if 'textbox "Order number"' in line)
ref = box.split("[ref=")[1].split("]")[0]
```

- **Why not a fixed `e4`:** refs depend on the page structure. When the page became a `<form>`, the
  textbox ref changed. A test that reads the ref from the snapshot works like the agent does.

## Try it

1. Change the practice page back to a button with a click handler only. Check: the form test fails.
