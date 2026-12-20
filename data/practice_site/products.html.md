# `data/practice_site/products.html`

## What this file does
A products page whose table is built by JavaScript, 300 ms after the page loads.

## Why it exists
It is the case where `fetch_page` (lesson 21) fails and a browser works. Measured: the plain GET
text has no "Volt Cargo"; the browser snapshot does.

## Block by block

```js
setTimeout(() => {
  const body = document.querySelector("#products tbody");
  body.innerHTML = "<tr><th>Name</th><th>Category</th><th>Price</th></tr>" + ...;
}, 300);
```

- **What:** the rows appear after a wait, as on many real shop pages that load data first.
- **Why the prices match `agentkit/sample_data.py`:** an eval (lesson 28) can check a browser answer
  against the same data that the SQL lesson uses.
