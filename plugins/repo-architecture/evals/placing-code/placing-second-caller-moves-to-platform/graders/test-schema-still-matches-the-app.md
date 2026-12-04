---
type: regex
target: { source: file, path: tests/integration/schema.py }
pattern: 'bookmarks_resolvers\(http, clock\)'
match: not_contains
---
