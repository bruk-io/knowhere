---
name: writing-bash-scripts
description: 'Writes, changes or reviews a bash script from a template and a helper library adapted from ralish/bash-script-template. Claude otherwise writes each script from scratch: echo and sed -i, GNU-only flags and bash 4 features that break on a stock Mac, no error trap so set -e fails in silence, and help and messages mixed into stdout. Load this before writing, changing, reviewing or advising on any bash script, even a small one.'
---

# Writing bash scripts

For anyone writing a new bash script, changing one, or reviewing one.

## The files

Copy these from `${CLAUDE_SKILL_DIR}/templates` with `cp`, keeping the executable bit. Never retype them.

| Template | Goes to | What it is |
|---|---|---|
| `scripts/example` | `<dir>/<name>` | A starting point for any script, with usage, options, traps and `main` |
| `scripts/lib.sh` | `<dir>/lib.sh`, beside the script | The helpers every script sources: traps, exit, colour, cron mode, a lock, printing, dependency checks |
| `.shellcheckrc` | the repository root | Every optional ShellCheck rule but one, and how to find `lib.sh` |
| `.gitattributes` | merged into `.gitattributes` | LF line endings for the scripts |
| `.editorconfig` | merged into `.editorconfig` | Four spaces and indented `case` branches, which shfmt also reads |

`lib.sh` ends with the MIT notice of the template it was adapted from. Leave the notice in place.

## Writing a script

1. Copy `scripts/example`, then change its usage, its options and `main`. Keep the traps, `script_init`, `parse_params` and the sourcing guard at the bottom, which lets a test source the script and call its functions.
2. Check for every program the script calls with `check_binary` before it does any work.
3. A script that hands over to another program `exec`s it, so signals reach that program and its exit code is the script's.
4. Run the script once, and once with a wrong argument, before saying it is done. ShellCheck with the template's `.shellcheckrc` has to pass.

## How scripts are written

`${CLAUDE_SKILL_DIR}/references/shell.md` has the conventions and why each exists: bash 3.2, the top of a script, the traps, where a script runs from, options and help, exit codes, output, portable tools, temporary files, locks and cron mode. Read it before changing a template, reviewing a script, or writing anything the templates do not show.
