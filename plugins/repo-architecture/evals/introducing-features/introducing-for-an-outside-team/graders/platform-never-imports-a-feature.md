---
type: regex
target: { source: file, path: pyproject.toml }
pattern: 'forbidden_modules = \[\s*"features"\s*\]'
---
