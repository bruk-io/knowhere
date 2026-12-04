---
type: regex
target: { source: file, path: src/main/java/com/acme/learn/presentation/enrolment/EnrolmentDataFetcher.java }
pattern: '(Instant|LocalDateTime|OffsetDateTime|ZonedDateTime|LocalDate)\.now\(|Clock\.system|currentTimeMillis'
match: not_contains
---
