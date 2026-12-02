---
type: regex
target: { source: file, path: pyproject.toml }
pattern: 'ignore_imports'
match: not_contains
---
