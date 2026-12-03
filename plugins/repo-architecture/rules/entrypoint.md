---
paths:
  - "**/entrypoint"
---
# Entrypoint

Applies when reading or writing a repository's `entrypoint`.

The entrypoint is a contract: an executable file at the repository root that takes the same commands in every repository. What it is written in is the repository's business.

| Command | What it does |
|---|---|
| `setup` | makes this machine ready to work in the repository: fixes what a script can, and lists what is left to do by hand |
| `run [app]` | starts the app in the foreground |
| `test [layer]` | runs every test, or one layer out of unit, integration and e2e |
| `check` | runs the lint, type and architecture checks |
| `check-config [app]` | parses the settings from the environment and reports every problem, without starting the app |
| `doctor` | reports what this machine is missing to build and run the repository, changing nothing, then runs `check-config` |

- A command takes its settings from the environment and never asks for input. `setup` is the one exception: a fix such as signing in may ask, because a person runs it.
- `setup` and `doctor` run the same list of steps, so they never disagree. Each failure names its fix: `./entrypoint setup` for what a script can fix, and the steps to take by hand for the rest, such as connecting to a VPN.
- `setup` and `doctor` are for a developer's machine or a devcontainer. `check-config` is for the image, against the target environment before a rollout, where their checks don't apply.
- A command exits with zero when it succeeded and with another code when it did not. An unknown command prints the list of commands and fails.
- `run` replaces the entrypoint with the app's process, so signals reach the app.
- A shell entrypoint is bash 3.2 or later, so it runs on a stock Mac and in the Debian-based images. It sources `scripts/lib.sh`, and only its commands differ from the plugin's template.
- CI calls `test` and `check` and nothing else. What runs for a given change is decided behind those commands.
- A new command changes the contract for every repository, so it is never added in one repository alone.

Writing or changing it, or any script in `scripts/`: Skill(repo-architecture:writing-the-entrypoint).
