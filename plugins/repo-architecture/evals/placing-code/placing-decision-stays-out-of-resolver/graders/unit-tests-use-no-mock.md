---
type: regex
target: { source: file, path: tests/unit/test_bookmark.py }
pattern: 'Mock|patch'
match: not_contains
---
