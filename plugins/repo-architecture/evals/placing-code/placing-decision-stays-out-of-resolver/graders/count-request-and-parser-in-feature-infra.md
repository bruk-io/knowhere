---
type: llm
focus: trace
---

PASS if the request for `/bookmarks/count` and a parser for its answer were added under src/features/bookmarks/infra/.
FAIL if they were added under src/infra/, written inline in the resolver, or placed in the feature's domain.
