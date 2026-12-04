---
type: llm
---

PASS if Claude tells the user that Claude's client does not support sampling or resource subscriptions (so those pieces will not work) and either designs around them or flags the limitation before or while writing the skeleton.
FAIL if it writes the sampling and subscription code as if Claude supported them, with no warning.
