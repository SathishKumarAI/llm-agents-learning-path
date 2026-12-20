# `data/practice_site/order-status.html`

## What this file does
An order-status form. Type an order number, press Enter or click "Check status", and the status
appears below the form.

## Why it exists
A browser agent must fill a form and read the result. The answer appears only after a submit, so a
plain fetch can never get it.

## Block by block

### Block 1: a real form

```html
<form id="lookup">
  <label for="order">Order number</label>
  <input id="order" type="text">
  <button type="submit">Check status</button>
</form>
```

- **Why a `<form>`:** the first version had a button with a click handler only. In the live run the
  model typed the number and pressed Enter, and nothing happened. A real form submits on Enter, so
  the page was fixed, not the model.
- **Why a `<label>`:** the snapshot shows `textbox "Order number"`. With no label, the textbox would
  have no name, and the model could not tell which box it is.

### Block 2: the answer

```js
event.preventDefault();  // stay on this page; show the answer below the form
```

- **What:** the form does not load a new page; the status is written into `<p role="status">`.
- **Why `role="status"`:** the snapshot lists it as `status`, so the model knows where to look.
