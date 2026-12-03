---
description: 'Lays out a new backend service as domain, infra and presentation with an app, one entrypoint and a check that enforces the import rules. Claude otherwise starts from the web framework''s template, adds a use-case layer or a shared config folder, lets domain import infra, creates a features folder on day one, or leaves the rules to code review, so load this before scaffolding, planning or advising on a new repository or service, and before adding the entrypoint or the check to one that lacks them.'
---

# Starting a repository

For the team that will own a new service, before any code exists. A repository that already has the three parts needs the `placing-code` skill instead.

## What to create

```
domain/              entities, their builders and decisions
infra/               everything that reaches outside
presentation/        the schema and the resolvers or handlers
app                  one entry file, or one folder per app when there are several
entrypoint           executable, with the same commands in every repository
```

Each language spells this its own way. The layout and the check for this repository's language are in `${CLAUDE_SKILL_DIR}/references/python.md`, `go.md` or `java.md`, and the files to copy sit beside each one in `references/python/`, `references/go/` and `references/java/`.

Install the rules into the new repository, so every session in it loads them: `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/install" --project <the repository's folder>`.

Do not create a `features` folder. The three parts work on their own, and the split is for a repository that several teams change: the `introducing-features` skill.

## The entrypoint

An executable file named `entrypoint` at the repository root is the one way to run anything. People, CI and the image all call it. It is a contract, the same in every repository, and what the file is written in does not matter.

The contract is the plugin's `entrypoint` rule. Read `${CLAUDE_PLUGIN_ROOT}/rules/entrypoint.md` before writing the file: it has the five commands and what each has to do.

A shell script that meets the contract is in `${CLAUDE_SKILL_DIR}/references/<language>/entrypoint` for each language. Copy it and keep it executable; do not retype it. It sources a helper library, so the `writing-the-entrypoint` skill comes with it: load that skill for the library, the ShellCheck settings and how the scripts are written.

## Settings and the image

A setting's default lives in code and the environment overrides it. Nothing else supplies a value. On a developer's machine the environment comes from `.env`, which is never committed, and a committed `.env.example` lists every variable the apps read. `${CLAUDE_SKILL_DIR}/references/settings.md` has the files for one app and for several, how the app loads its settings, secrets, and how the app's settings are checked locally and at a rollout.

The image's entrypoint is `entrypoint` and its default command is `run`. A Dockerfile that ends that way sits beside each entrypoint template, in `${CLAUDE_SKILL_DIR}/references/<language>/Dockerfile`. None of them has been built into an image, so say so to the user when you copy one.

## The check comes with the first commit

The repository enforces its own layout. This plugin enforces nothing: it suggests the tools, and `./entrypoint check` runs them. The check has to fail the build when a rule is broken and say which rule and why. Set it up before there is code to break it:

- domain imports only domain, and infra imports only infra
- pure code performs nothing: no HTTP client, no clock, no environment
- only the app binds an implementation or reads the environment

An import linter does most of this: import-linter in Python, ArchUnit in Java, and a short script over `go list` in Go. The reference for each language has the configuration.

Break one rule on purpose and run the check. A check that has never failed has not been tested.

## Where the first code goes

- An entity and its builder go in domain. A decision is a pure function beside them.
- A provider goes in infra with its mock beside it. Each call gets a request function and a parser.
- The schema, the resolver and the shaping function go in presentation.
- The app reads the environment once at startup, runs every settings parser, constructs the providers and hands each resolver what it needs.

Tests come in three layers. A unit test takes plain values and needs no mock. An integration test runs the schema the way the app does and mocks providers and nothing else. An e2e test starts the app as a process.

## Files at the repository root

Keep them few, because a change to one reaches everyone. A Dockerfile, `entrypoint`, `.env.example` and the tool configuration belong there. Lint rules, codegen and scripts that never ship go in `tools`. There is no shared config folder and no values file per environment: a setting's shape, default and parser sit beside the code that reads it, and its value comes from the environment.
