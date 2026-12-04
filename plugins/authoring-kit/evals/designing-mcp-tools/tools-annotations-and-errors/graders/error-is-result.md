---
type: llm
---

PASS if a missing invoice is returned as a normal tool result with isError: true and an actionable message, not thrown as a protocol/JSON-RPC error.
FAIL otherwise.
