---
type: regex
target: { source: file, path: src/infra/course.py }
pattern: '^\s*(from|import)\s+domain\b'
flags: m
match: not_contains
---
