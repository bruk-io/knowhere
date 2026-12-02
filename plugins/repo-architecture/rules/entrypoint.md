---
paths:
  - "**/entrypoint"
---
# Entrypoint

Applies when reading or writing a repository's `entrypoint`.

The entrypoint is a contract: an executable file at the repository root that takes the same commands in every repository. What it is written in is the repository's business.

| Command | What it does |
|---|---|
| `run [app]` | starts the app in the foreground |
| `test [layer]` | runs every test, or one layer out of unit, integration and e2e |
| `check` | runs the lint, type and architecture checks |
| `check-config [app]` | parses the settings from the environment and reports every problem, without starting the app |

- A command takes its settings from the environment and never asks for input.
- A command exits with zero when it succeeded and with another code when it did not. An unknown command prints the list of commands and fails.
- `run` replaces the entrypoint with the app's process, so signals reach the app.
- CI calls `test` and `check` and nothing else. What runs for a given change is decided behind those commands.
- A new command changes the contract for every repository, so it is never added in one repository alone.

Starting one from a template: Skill(repo-architecture:starting-a-repository).
