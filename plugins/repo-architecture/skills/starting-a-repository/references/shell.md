# Shell scripts

How the entrypoint and any other script in a repository is written when it is shell. Most of it follows Maciej Radzikowski's [Minimal safe Bash script template](https://betterdev.blog/minimal-safe-bash-script-template/). `tests/test_plugin.py` fails a template that breaks the rules a program can see.

`shell/script` beside this file is a starting point for any script other than the entrypoint, laid out the way the author's [gist](https://gist.github.com/m-radzikowski/53e0b39e9a59a1518990e76c2bff8038) is: `usage`, `cleanup`, `setup_colors`, `msg`, `die`, `parse_params`, then `main`. It was written for this plugin rather than copied, because the gist states no licence, and it differs where the gist would break a rule here: `msg` prints with `printf` instead of interpreting escapes, and the arguments are counted before they are kept, so an empty array never meets `set -u` on bash 3.2.

## Which shell

Bash 3.2 or later. That is what a stock Mac has, and the Debian and Ubuntu images the Dockerfiles start from have a later one. Alpine and distroless images have no bash, so a repository that uses one gives its image an entrypoint the image can run.

Bash 4 features are out: associative arrays (`declare -A`), `mapfile` and `readarray`, case conversion such as `${var,,}` and `${var^^}`, and `local -n`. An array that might be empty is not expanded under `set -u`, because bash before 4.4 calls an empty `"${array[@]}"` unbound.

## The top of the file

```bash
#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
```

- `env` finds bash wherever it is installed.
- `-e` stops at the first failing command, `-u` at an unset variable, and `pipefail` makes a pipeline fail when any part of it does.
- Add `-E` when the script has an `ERR` trap, so functions inherit it.
- The entrypoint moves to the repository root so every command can use paths relative to it. That is safe because it is always run from the root and its arguments are command names, not paths.
- Any other script stays where it was called from, because moving breaks a relative path passed as an argument. It finds its own folder with `script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" >/dev/null 2>&1 && pwd -P)"`: the `cd` runs inside the command substitution's subshell, so the caller's directory is untouched, and the script builds its own paths from `$script_dir`.

## Commands, flags and help

- A `usage` function near the top prints the commands. `-h` and `--help` print it to stdout and exit 0. A mistake prints it to stderr and exits 64.
- Global flags come before the command, parsed with `while [[ $# -gt 0 ]]` and a `case`. Short options can use the builtin `getopts`. External `getopt` behaves differently on macOS and Linux, so it is never used.
- The first argument that is not a flag is the command. Each command is a function, `cmd_<name>`, and one `case` at the bottom routes to it.
- A command that hands over to another program `exec`s it, so signals reach that program and its exit code is the script's.

## Output

- Use `printf '%s\n' "$text"`, never `echo`, whose handling of `-n`, `-e` and backslashes differs between shells.
- Results go to stdout and messages go to stderr. A script whose output may be piped keeps stdout clean.
- Colour only when stderr is a terminal (`[[ -t 2 ]]`), `NO_COLOR` is unset and `TERM` is not `dumb`.

## Portable tools

| Task | Not this | This |
|---|---|---|
| Edit a file in place | `sed -i`, which needs a backup suffix on macOS | `sed '...' file > "$tmp" && mv "$tmp" file` |
| Find a program | `which`, whose output and exit code vary | `command -v name >/dev/null 2>&1` |
| A temporary file | a fixed path such as `/tmp/name` | `tmp="$(mktemp)"` or `mktemp -d` |

## Cleanup and dependencies

- Register a trap as soon as something needs cleaning up, and write the cleanup so it tolerates work that was only half done:

  ```bash
  tmp_dir="$(mktemp -d)"
  trap 'rm -rf "$tmp_dir"' EXIT
  ```

- Check for the external tools the script calls before doing anything, with `command -v`, and say on stderr which one is missing and how to install it.
