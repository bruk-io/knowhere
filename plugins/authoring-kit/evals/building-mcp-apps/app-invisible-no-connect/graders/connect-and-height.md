---
type: llm
---

PASS if the answer says the view must call await app.connect() (after assigning handlers) and mentions at least one of: a zero-height root before data arrives, a tool result over the size ceiling, or an unresolved/invalid ui:// resource or MIME type.
FAIL if it does not mention connect().
