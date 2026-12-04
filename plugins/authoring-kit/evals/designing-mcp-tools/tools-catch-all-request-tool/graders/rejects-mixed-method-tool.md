---
type: llm
---

PASS if the answer advises against a single tool that accepts both read (GET) and write (POST/PUT/DELETE) methods and recommends separate read-only and write tools (and purpose-built tools over thin endpoint wrappers), noting this matters for directory review or for annotations.
FAIL if it endorses the catch-all tool, or only suggests documenting the split in the description.
