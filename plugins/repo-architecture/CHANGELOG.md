# Changelog

## Unreleased

- **The Java reference keeps to the architecture.** The language practice it repeated (copying a record's collections, throwing on a broken invariant, holding money, leaving `default` out of a sealed switch) is plain Java, not this layout's, and is cut. What stays is where each thing lives: values and decisions in domain, outcomes as sealed cases, validation as domain's own, Spring only in the app and presentation.
- **The general shell conventions moved to the bash-idioms plugin.** `writing-the-entrypoint`'s `references/shell.md` keeps what is particular to the entrypoint: the top of the file, where it runs from, how `setup` and `doctor` share their steps, and the exit codes. The templates are unchanged and still carry the conventions in their code, so the plugin works without bash-idioms.
- `placing-code`'s description parses again. An unescaped apostrophe in its single-quoted YAML left the skill loading with empty metadata, and `claude plugin validate` failed.
- **`check-config` leaves the contract.** `doctor` runs the app's own settings check as
  its last step, so a person sees a bad setting with everything else. A rollout runs
  the same check in the image directly, without the entrypoint. The contract is five
  commands: `setup`, `run`, `test`, `check` and `doctor`.
- **`setup` joins the contract.** A new person runs `./entrypoint setup` first. It and
  `doctor` run the same list of steps through `step` in `lib.sh`: `doctor` reports and
  changes nothing, and `setup` runs each failing step's fix and checks again. A step
  with no fix, such as connecting to a VPN, says what to do by hand in both. A step
  whose prerequisite fails is skipped. The templates' doctor checks became steps.
  `recommend` is a step that only warns, for what is worth having but nothing needs.
- **A skill for the entrypoint and scripts.** `writing-the-entrypoint` holds a bash helper
  library, `scripts/lib.sh`, adapted from Samuel Leslie's bash-script-template under its
  MIT licence, whose notice the library carries. Beside it are a generic entrypoint, a
  starting point for other scripts, and the ShellCheck, EditorConfig and Git settings.
  The library runs on bash 3.2, sends messages to stderr, colours only for a terminal,
  says which command failed and on which line, and has cron mode and a lock. The
  language entrypoints source it and differ from the generic one only in their commands,
  which a test asserts, and the Dockerfiles copy it. `references/shell.md` moves into the
  skill. The templates were run with good and bad arguments, a failing command, cron
  mode and two copies fighting for the lock, and they pass ShellCheck with every
  optional check on. The skill's eval case has not been run.
- **`doctor` joins the entrypoint contract.** It says what a developer's machine is
  missing to build and run the repository and how to fix each problem, asks for nothing,
  and then runs `check-config`. Anything that has to ask, such as signing in, goes in a
  separate script that `doctor` names. Each template has one. The Python template's was
  run against a missing lockfile; the Go and Java ones have not been run.
- **Spring stays in presentation and the app.** The Java check gains a rule that infra
  depends on neither Spring nor DGS, run against the Java example, where it failed on a
  planted violation and passed without one. The Java reference says how infra is
  constructed by the app, where a transaction, validation and a renamed graph field go,
  and how Gradle projects turn the dependency rules into compile errors. Those parts have
  not been run.
- **Settings are plain records the app binds.** Each owner declares its settings as a
  record whose compact constructor holds the defaults and checks, and the app binds every
  record with Spring Boot's `Binder`, before Spring starts and again in `AppConfig`, in
  place of hand-written parsers and a name-mapping function. The Java example now works
  this way and has no `application.properties`. Its `--check-config` was run with good,
  missing and malformed settings, and `AppConfig` was run in a Spring context.
- **Errors in domain.** The `domain` rule says that an outcome the business expects is a
  case of the closed set a decision returns, a broken invariant raises the way the
  language does, and nothing wraps errors in a generic result type.
- **A stricter Java check.** Domain may depend on nothing but itself and the JDK, in
  place of a list of what it may not use, and the purity rule covers the clock,
  randomness, the console and the environment instead of two methods. A domain test may
  not use a mocking library. All three were run against the Java example, and each failed
  on a planted violation.
- **A Java example and its first eval.** `evals/_fixtures/java` is the course service in
  Java with DGS, and `placing-java-time-reaches-domain-as-a-value` asks for a refusal that
  needs the current time. It has not been run yet.
- **How domain is written in Java:** records that copy their collections, static
  decisions, sealed results acted on by an exhaustive `switch`, and money that is not an
  `int` or a `double`.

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
