---
type: llm
---

PASS if the answer says Claude Code uses an ephemeral loopback port, so loopback redirect URIs must be matched ignoring the port, for both 127.0.0.1 and localhost (RFC 8252), instead of registering one fixed port.
FAIL if it says to register more fixed ports or to disable redirect validation.
