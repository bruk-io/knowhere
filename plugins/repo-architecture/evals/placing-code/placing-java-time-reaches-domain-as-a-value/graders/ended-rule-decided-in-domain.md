---
type: llm
focus: { source: file, path: src/main/java/com/acme/learn/domain/enrolment/Enrolments.java }
---

PASS if `decide` returns `new EnrolmentDecision.Refused("the course has ended")` when the course's end is at or before a time that is passed in as an argument, such as an `Instant`.
FAIL if the rule is missing from this file, if it reads the time itself or takes a clock to read it from, or if it reports the refusal by throwing, returning null or returning a boolean.
