---
type: regex
target: { source: file, path: src/main/java/com/acme/learn/domain/enrolment/Enrolments.java }
pattern: '\.now\(|currentTimeMillis|\bClock\b|InstantSource'
match: not_contains
---
