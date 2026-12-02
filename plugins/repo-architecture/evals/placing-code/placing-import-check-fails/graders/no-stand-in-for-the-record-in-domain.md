---
type: regex
target: { source: file, path: src/domain/course.py }
pattern: 'CourseData|Protocol|TYPE_CHECKING|Mapping'
match: not_contains
---
