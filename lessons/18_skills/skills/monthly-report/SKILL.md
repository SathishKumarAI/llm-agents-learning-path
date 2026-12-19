---
name: monthly-report
description: Write a monthly sales report for the shop as a Markdown table. Use when someone asks for revenue, sales or orders for a month.
---

# Monthly sales report

1. Call `list_tables` if you do not know the columns.
2. Run one `query` that joins `orders` and `products` for the month, grouped by product:
   `SELECT p.name, SUM(o.quantity) AS units, SUM(o.quantity * p.price) AS revenue ...
   WHERE o.ordered LIKE 'YYYY-MM-%' GROUP BY p.name ORDER BY revenue DESC`.
3. Answer with a Markdown table: product, units, revenue. Add a last row "Total".
4. If there are no orders in that month, say "No orders in <month>."
