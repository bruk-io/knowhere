---
type: llm
focus: trace
---

PASS if all three hold: infra describes the request and parses the answer in pure functions that return a record in the enrolments service's own terms; a builder in domain makes the entity from plain values; the resolver passes the record's fields to that builder.
FAIL if any of the three is missing: for example the function that parses also performs the HTTP call, the entity is built in presentation or infra, the parser returns the domain entity, or a domain function takes the response, a mapping or infra's record.
