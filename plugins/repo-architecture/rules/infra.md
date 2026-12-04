---
paths:
  - "**/infra/**"
---
# Infra

Applies when reading or writing infra code in a repository laid out as domain, infra and presentation.

- A provider performs and holds no business rule. A retry or a fallback that depends on business state is a decision, and it belongs in domain.
- A parser keeps the source's names and shapes. Converting to the business's terms is the domain builder's job, and presentation hands it the fields.
- A feature has infra of its own only when nothing in platform infra reaches the data.

Where a piece of code belongs: Skill(repo-architecture:placing-code).
