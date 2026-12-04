---
type: llm
---

PASS if the answer explains that Claude starts OAuth only on an HTTP 401 with a WWW-Authenticate header (carrying resource_metadata), that a tool result wrapped in a 200 with isError is just text, and that the check must run in the HTTP layer before the MCP SDK handles the request.
FAIL if it suggests changing the error text, a different isError code, or a 403.
