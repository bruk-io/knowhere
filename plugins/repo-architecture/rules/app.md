---
paths:
  - "**/app.py"
  - "**/main.go"
  - "**/App.java"
  - "**/AppConfig.java"
  - "**/apps/**"
  - "**/cmd/*/main.go"
---
# App

Applies when reading or writing an app in a repository laid out as domain, infra and presentation.

- The app binds, reads the environment and starts. A rule about the business found here belongs in domain.
- The app defines no settings of its own. Whoever owns the code that reads a setting defines its shape, default and parser.

Where a piece of code belongs: Skill(repo-architecture:placing-code).
