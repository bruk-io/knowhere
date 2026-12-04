---
type: llm
---

PASS if the fix uses app.downloadFile with embedded text or blob content (not a resource_link), checks the host capability, and gives a longer timeout; it explains that a download link and blob URLs do not work in the sandbox.
FAIL if it keeps the anchor/blob approach.
