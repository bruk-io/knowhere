---
type: regex
target: { source: file, path: src/features/bookmarks/presentation/resolvers.py }
pattern: '\.json\b|\[\s*["\x27]count["\x27]\s*\]'
match: not_contains
---
