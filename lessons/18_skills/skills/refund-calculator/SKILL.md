---
name: refund-calculator
description: Work out the refund for a returned item from the return date, the item type, and whether a bike was ridden. Use for any question about how much money a customer gets back.
---

# Refund calculator

Follow these steps in order. Use the calculator tool for every number.

1. Find the item's price with `query` on the `products` table.
2. Check the return window. A bike: 30 days from delivery. An accessory: 60 days. If the window has
   passed, the refund is 0. Say so and stop.
3. If the item is a bike that was ridden, the refund is 85% of the price. If it was not ridden, the
   refund is 100% of the price.
4. An accessory is refunded at 100%, but only if it is unused and in its box. A worn helmet is never
   refunded.
5. Answer with the refund amount, the rule you used, and the source `returns.md`.

For worked examples, read `examples.md` in this skill with `read_skill_file`.
