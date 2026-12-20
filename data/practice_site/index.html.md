# `data/practice_site/index.html`

## What this file does
The home page of the practice site: a heading, a line of text, and two links (Products, Order
status).

## Why it exists
A browser agent must navigate. This page tests the first step: find a link in the snapshot and
click it.

## Block by block

```html
<nav>
  <a href="products.html">Products</a>
  <a href="order-status.html">Order status</a>
</nav>
```

- **What:** a `<nav>` with two links. In the snapshot: `navigation`, then `link "Products" [ref=e5]`.
- **Why `<nav>`:** the snapshot shows roles. A `<nav>` tells the model "these are the site's menus".
