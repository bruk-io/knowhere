# Shell scripts

How `./entrypoint` and every script in `scripts/` is written. The general bash conventions are in the templates themselves; this covers what is particular to the entrypoint. The templates come from two places:

- Samuel Leslie's [bash-script-template](https://github.com/ralish/bash-script-template), MIT. `templates/scripts/lib.sh` is adapted from its `source.sh`, and `.shellcheckrc` and `.editorconfig` come from its settings.
- Maciej Radzikowski's [Minimal safe Bash script template](https://betterdev.blog/minimal-safe-bash-script-template/): stdout for results and stderr for messages, colour only for a person at a terminal, and a script that stays in the folder it was called from.

The plugin's tests fail a template that breaks a rule here that a program can see, and `./entrypoint check` runs ShellCheck over the repository's own scripts.

## The top of a script

```bash
#!/usr/bin/env bash
if [[ ${DEBUG-} =~ ^(1|yes|true)$ ]]; then
    set -o xtrace
fi
set -Eeuo pipefail
# shellcheck source=scripts/lib.sh
source "$(dirname "${BASH_SOURCE[0]}")/scripts/lib.sh"
```

- `env` finds bash wherever it is installed.
- `DEBUG=1` traces every command, for when something goes wrong in CI. The original template's pattern lacks the brackets, so `^1|yes|true$` also matches any value containing `yes`.
- `-e` stops at the first failing command, `-u` at an unset variable, `pipefail` fails a pipeline when any part fails, and `-E` passes the ERR trap into functions.
- A script in `scripts/` names the library as `# shellcheck source=lib.sh`, because `.shellcheckrc` looks beside the script. A script in `scripts/` that a test might source sets those options only when it is run, with `if ! (return 0 2> /dev/null)`, and calls `main` the same way.

## Where a script runs from

- The entrypoint moves to the repository root after it has parsed its options, so every command can use paths relative to it. That is safe because its arguments are command and layer names, not paths.
- Any other script stays where it was called from, because moving breaks a relative path passed as an argument. `script_init` sets `script_dir` without moving, by running its `cd` inside a command substitution, and `orig_cwd` to where the script was called from.

## setup and doctor

Both run the repository's `checks` function, a list of `step` calls in the order setup has to do them. `lib.sh` has `step`, so the two commands differ only in `step_mode`:

```bash
step 'GitHub CLI signed in' gh_signed_in gh_sign_in 'Run: gh auth login' gh_installed
```

That is a description, a check, a fix or `''`, what to do by hand or `''`, and then the checks that must pass first. A step whose prerequisite fails is skipped rather than failed, so one missing tool does not produce a page of failures. In `doctor`, a failing step with a fix says `Run: ./entrypoint setup`, and one without says what to do by hand. In `setup`, the fix runs, the check runs again, and only then does the step fail.

Something worth having that nothing depends on, such as an editor plugin or Claude Code, is a `recommend` instead: a description, a check, the advice, and any checks it needs first. It prints a `warn` line when the check fails, never fails `doctor`, and has no fix, so `setup` leaves it to the person.

```bash
recommend 'Claude Code installed' claude_installed 'Install it: https://code.claude.com/docs/en/setup'
```

## Exit codes

0 for success, 1 when something outside the script failed, 2 when the script itself is wrong, such as a command that is not written yet, and 64 when the script was called wrongly. `script_exit message code` ends a script with one of them.

