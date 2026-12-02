---
type: regex
target: { source: file, path: src/test/java/com/acme/learn/domain/enrolment/EnrolmentsTest.java }
pattern: 'Mockito|@Mock\b|mock\('
match: not_contains
---
