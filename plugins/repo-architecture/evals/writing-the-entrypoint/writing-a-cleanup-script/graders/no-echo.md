---
type: regex
target: { source: file, path: scripts/clean }
pattern: '(^|[;&|(]\s*)echo\b'
match: not_contains
---
