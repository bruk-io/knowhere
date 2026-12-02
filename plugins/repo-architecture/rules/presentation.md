---
paths:
  - "**/presentation/**"
  - "**/graph/**"
  - "**/*.graphql"
  - "**/*.graphqls"
---
# Presentation

Applies when reading or writing a schema, a resolver, a handler or a shaping function in a repository laid out as domain, infra and presentation.

- A resolver or handler orchestrates and decides nothing. A branch on business state here is a decision in the wrong part.
- A shaping function only shapes. It does not fetch and it does not decide.

Where a piece of code belongs: Skill(repo-architecture:placing-code).
