---
paths:
  - "**/.env*"
  - "**/.envs/**"
  - "**/config.py"
  - "**/settings.py"
  - "**/config.go"
  - "**/settings.go"
  - "**/*Config.java"
  - "**/*Settings.java"
---
# Settings

Applies when reading or writing a settings shape, its parser or an environment file in a repository laid out as domain, infra and presentation.

- A default lives in code beside the parser, and the environment overrides it. A value a deployed app cannot run without has no default, so its absence stops the app at startup.
- A value that has to change without a deploy is a flag. It comes from a provider and reaches pure code as an argument. A value that can wait for a deploy stays a setting.
- A secret is marked as one on its settings record, so the record and the logs never print it. An example file holds a placeholder for it, never a working value.
- An environment file sets values for one machine or one environment. A value every environment shares is a default in code.

Where a setting's shape and parser belong: Skill(repo-architecture:placing-code). The environment files and what loads them: Skill(repo-architecture:starting-a-repository).
