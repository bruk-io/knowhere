# Changelog

## 0.1.0

The first version in the knowhere marketplace.

- **Eight rules to install.** `domain`, `infra`, `presentation`, `app`, `features`,
  `entrypoint`, `settings` and `image`, each with `paths` and a few bullets of judgement.
  The `entrypoint` rule holds the contract. `scripts/install` copies them into a
  project's `.claude/rules/` or the user's own, where Claude Code loads them natively.
- **Five skills:** `starting-a-repository`, `placing-code`, `introducing-features`,
  `adding-a-feature` and `installing-rules`.
- **An entrypoint template per language**, for the contract every repository's
  `entrypoint` meets: `run`, `test`, `check` and `check-config`. A Dockerfile beside
  each one uses it as the image's entrypoint. The Dockerfiles are not built yet.
- **Settings.** Environment files, secrets and how an app loads its settings, with the
  function that reports every wrong setting at once in Python, Go and Java.
- **No hooks.** The plugin enforces nothing. A repository enforces its own layout in its
  `check` command, and the skills suggest an import linter for each language.
- **Evals.** Ten cases under `evals/` for `claude plugin eval`, across the four skills
  Claude loads on its own, with a small example service as the starting repository.
