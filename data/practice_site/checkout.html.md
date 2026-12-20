# `data/practice_site/checkout.html`

## What this file does
A checkout page with a test card number, an email, a "Buy now" button and a "Save for later" button.
A click shows the result in a status line.

## Why it exists
It holds the two risks of lesson 26: personal data on a page, and a button that spends money.

## Block by block

```html
<p>Card on file: 4111 1111 1111 1111. Receipt to ada.rao@example.com.</p>
```

- **What:** `4111 1111 1111 1111` is the standard test Visa number. It passes the Luhn check, so
  `PIIMiddleware` detects it like a real card.

```html
document.getElementById("buy").onclick = () => { result.textContent = "Order placed: 3150 charged"; };
```

- **What:** the page state that tells the truth. Lesson 26 reads it after the run, because a model
  can say that it clicked when it did not.
