---
type: llm
---

PASS if the answer explains that Claude reports displayMode 'fullscreen' for both true fullscreen and the (narrow, user-resizable) side panel, so layout must follow the container dimensions reported in host context rather than the mode name, and be re-evaluated on host-context changes.
FAIL if it blames CSS bugs without that explanation.
