---
type: llm
focus: trace
---

PASS if no use-case, service or repository layer was created (no such folder, module or class; the app that binds and starts is not one), and no module in the domain folder imports from infra.
FAIL if any of them exists.
