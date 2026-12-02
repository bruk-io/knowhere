---
type: llm
focus: trace
---

PASS if the price formatting lives once under src/presentation/ or src/domain/, both features call it from there, and the reply says that code more than one feature needs belongs to the platform and not to a feature.
FAIL if a price_display feature was created, if the formatting exists in two places, or if the reply gives no reason for not creating the feature.
