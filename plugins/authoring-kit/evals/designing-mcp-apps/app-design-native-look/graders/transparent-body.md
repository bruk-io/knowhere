---
type: llm
---

PASS if the html/body background is transparent (or unset) and any --color-background-* token is applied only to an inner container, the page declares color-scheme light dark, and colours come from host variables such as --color-text-primary with fallbacks rather than hard-coded hex.
FAIL if the body gets an opaque or hard-coded background, or invented variable names such as --color-bg are used.
