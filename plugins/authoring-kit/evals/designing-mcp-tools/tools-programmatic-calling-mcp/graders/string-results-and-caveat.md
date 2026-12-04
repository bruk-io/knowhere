---
type: llm
---

PASS if the answer says the code receives each tool result as a string it parses, so read tools meant for scripting should return stable, documented JSON (consistent field names, pagination), AND notes that Anthropic's documentation lists MCP connector tools as not callable programmatically (or says it cannot confirm that any Claude surface supports it), rather than promising the benefit.
FAIL if it promises users will get programmatic calling over MCP, or gives no guidance on result shape.
