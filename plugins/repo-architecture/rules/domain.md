---
paths:
  - "**/domain/**"
  - "**/internal/features/*/*.go"
---
# Domain

Applies when reading or writing domain code in a repository laid out as domain, infra and presentation.

- A builder takes plain values in the business's own terms. A value that keeps a source's field names or its date format has not been converted yet.
- A decision returns a value from a closed set, and presentation acts on it. Domain never performs what it decided.
- An outcome the business expects, a refusal included, is a case of that set. A broken invariant raises the way the language does, and nothing wraps errors in a generic result type.

Where a piece of code belongs: Skill(repo-architecture:placing-code).
