# Shell scripts

How `./entrypoint` and every script in `scripts/` is written. Most of it comes from two places:

- Samuel Leslie's [bash-script-template](https://github.com/ralish/bash-script-template), MIT. `templates/scripts/lib.sh` is adapted from its `source.sh`, and `.shellcheckrc` and `.editorconfig` come from its settings.
- Maciej Radzikowski's [Minimal safe Bash script template](https://betterdev.blog/minimal-safe-bash-script-template/): stdout for results and stderr for messages, colour only for a person at a terminal, and a script that stays in the folder it was called from.

The plugin's tests fail a template that breaks a rule here that a program can see, and `./entrypoint check` runs ShellCheck over the repository's own scripts.

## Which shell

Bash 3.2 or later. That is what a stock Mac has, and the Debian and Ubuntu images the Dockerfiles start from have a later one. Alpine and distroless images have no bash, so a repository that uses one gives its image an entrypoint the image can run.

Bash 4 features are out: associative arrays (`declare -A`), `mapfile` and `readarray`, case conversion such as `${var,,}` and `${var^^}`, and `local -n`. An array that might be empty is never expanded under `set -u`, because bash before 4.4 calls an empty `"${array[@]}"` unbound. That is also why the templates parse their arguments in `main` instead of handing the rest back in an array.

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

## The traps

`main` sets both before anything else:

```bash
trap 'script_trap_err "$?" "$LINENO" "$BASH_COMMAND"' ERR
trap script_trap_exit EXIT
```

The ERR handler prints which command failed, on which line and with which code, so a failure under `set -e` never ends in silence. The EXIT handler releases the lock, removes cron mode's log and resets the colour, and it runs on every exit. A script with cleanup of its own sets its own EXIT trap and calls `script_trap_exit` at the end of it.

## Where a script runs from

- The entrypoint moves to the repository root after it has parsed its options, so every command can use paths relative to it. That is safe because its arguments are command and layer names, not paths.
- Any other script stays where it was called from, because moving breaks a relative path passed as an argument. `script_init` sets `script_dir` without moving, by running its `cd` inside a command substitution, and `orig_cwd` to where the script was called from.

## Options, commands and help

- `script_usage` prints the help. `-h` and `--help` print it to stdout and exit 0. A mistake prints it to stderr and exits 64.
- Options are parsed with `while [[ $# -gt 0 ]]` and a `case`. Short options can use the builtin `getopts`. External `getopt` behaves differently on macOS and Linux, so it is never used.
- Every script takes `-h`, `-v` and `--no-colour`. A script that runs unattended also takes `--cron`.
- The entrypoint's options come before the command. Each command is a function, `cmd_<name>`, and the `case` in `main` routes to it.
- A command that hands over to another program `exec`s it, so signals reach that program and its exit code is the script's.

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

## Output

- Results go to stdout. Messages, help after a mistake and errors go to stderr, through `pretty_print`, `verbose_print` and `script_exit`. A script whose output is piped keeps stdout clean.
- Use `printf '%s\n' "$text"`, never `echo`, whose handling of `-n`, `-e` and backslashes differs between shells.
- Colour only when stderr is a terminal, `NO_COLOR` is unset, `TERM` is not `dumb` and `--no-colour` was not given. `colour_init` decides once, and every colour variable is empty when colour is off.

## Portable tools

| Task | Not this | This |
|---|---|---|
| Edit a file in place | `sed -i`, which needs a backup suffix on macOS | `sed '...' file > "$tmp" && mv "$tmp" file` |
| Find a program | `which`, whose output and exit code vary | `command -v name > /dev/null 2>&1`, or `check_binary` |
| A temporary file | a fixed path, or `mktemp --tmpdir`, which is GNU only | `mktemp` or `mktemp -d`, which honour `TMPDIR` on both. For a name you can recognise, call `tmp_root`, then `mktemp "$tmp_root/name.XXXXXX"` |

Set the cleanup trap as soon as a temporary file exists: `tmp="$(mktemp)"`, then `trap 'rm -f "$tmp"' EXIT`. Bash cannot strip `TMPDIR`'s trailing slash and fall back to `/tmp` in one expansion: `${TMPDIR%/:-/tmp}` strips the literal text `/:-/tmp`, is empty when `TMPDIR` is unset, and fails under `set -u`. `tmp_root` in `lib.sh` takes the two steps.

## Dependencies, locks and cron mode

- Check for every program a script calls before it does any work. `check_binary name 'how to install it'` ends the script with that advice when the program is missing.
- A script that must never run twice at once calls `lock_init user` or `lock_init system`. `mkdir` either creates the lock directory or fails, in one step, so two copies cannot both get it.
- In cron mode a script prints nothing unless it fails, and then prints everything it held back, with its path, parameters and exit code.

## Files that come with the scripts

- `.shellcheckrc` turns on every optional ShellCheck rule except SC2250, which asks for braces around every variable.
- `.gitattributes` keeps LF line endings on the scripts, because a script with CRLF endings fails in confusing ways.
- `.editorconfig` holds the layout, four spaces and indented `case` branches. shfmt reads the same settings.
