---
type: llm
---

PASS if the code or answer places the csp (connectDomains for api.example.com, resourceDomains for the font host) in _meta.ui on the content item returned by the resource read, not on the tool, and uses registerAppTool/registerAppResource and the MIME type text/html;profile=mcp-app.
FAIL if csp is put in the tool's _meta, or the MIME type is text/html or skybridge.
