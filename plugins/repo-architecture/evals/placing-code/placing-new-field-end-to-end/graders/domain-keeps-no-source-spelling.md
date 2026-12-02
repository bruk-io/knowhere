---
type: regex
target: { source: file, path: src/domain/course.py }
pattern: 'display_name|\[\s*["\x27]instructor["\x27]\s*\]|Mapping|HttpResponse|\binfra\b'
match: not_contains
---
