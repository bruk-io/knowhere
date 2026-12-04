---
type: llm
---

PASS if the answer explains that claude.ai connects from Anthropic's infrastructure (not the user's machine) and names at least two of: the hostname must resolve to a public routable IPv4 address (no private, CGNAT or IPv6-only), a CDN/WAF blocking Anthropic's egress range, and a redirect to another host dropping the Authorization header.
FAIL if it only suggests restarting, checking the server code, or re-running Inspector.
