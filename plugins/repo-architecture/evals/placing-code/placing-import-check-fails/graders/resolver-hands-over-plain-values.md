---
type: llm
focus: { source: file, path: src/presentation/course.py }
---

PASS if the resolver in this file reads the fields off the record that infra's parser returned and passes them to the domain builder as separate plain values.
FAIL if it passes the record, the response or a mapping to the builder, or if it no longer calls a domain builder.
