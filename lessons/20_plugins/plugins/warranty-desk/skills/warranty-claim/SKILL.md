---
name: warranty-claim
description: Decide if a broken part is under warranty and file the claim. Use when a customer reports a broken or failing frame, part or e-bike battery.
---

# Warranty claim

1. Call `warranty_years` with the part (`frame`, `brakes`, `gears`, `wheels`, `battery`). It gives
   the warranty in years, and for a battery the rule for capacity.
2. Compare with the age of the bike. If the warranty has ended, say so and stop.
3. A battery is replaced only if it keeps less than 60% of its first capacity within the warranty.
4. If the claim is valid, call `warranty_file_claim` with the order number, the part, and the name
   of the customer's photo file. A claim needs a photo. If there is no photo, ask for one.
5. Answer with the decision, the rule, and the claim number if one was filed.
