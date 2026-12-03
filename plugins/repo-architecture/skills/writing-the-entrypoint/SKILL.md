---
description: 'Writes or changes a repository''s ./entrypoint and the shell scripts in scripts/, from bash templates and a helper library adapted from ralish/bash-script-template. Claude otherwise writes each script from scratch: echo and sed -i, GNU-only flags, no error trap so set -e fails in silence, help and messages mixed into stdout, a verb added in one repository, or a Makefile in place of the entrypoint. Load this before writing, changing, reviewing or advising on an entrypoint or any shell script in a repository laid out as domain, infra and presentation, even a small one.'
---

# Writing the entrypoint

For anyone adding `./entrypoint` to a repository, changing one of its commands, or writing a script for `scripts/`.

The contract is the plugin's `entrypoint` rule, `${CLAUDE_PLUGIN_ROOT}/rules/entrypoint.md`: six commands, `setup`, `run`, `test`, `check`, `check-config` and `doctor`, the same in every repository. Read it first. A new command changes the contract for every repository, so it is never added in one.

## The files

Copy these from `${CLAUDE_SKILL_DIR}` with `cp`, keeping the executable bit. Never retype them.

| Template | Goes to | What it is |
|---|---|---|
| `templates/entrypoint` | `./entrypoint` | The six commands, with a stub for each and the steps `setup` and `doctor` share |
| `templates/scripts/lib.sh` | `./scripts/lib.sh` | The helpers every script sources: traps, exit, colour, cron mode, a lock, printing, dependency checks |
| `templates/scripts/example` | `./scripts/<name>` | A starting point for any other script |
| `templates/.shellcheckrc` | `./.shellcheckrc` | Every optional ShellCheck rule but one, and how to find `lib.sh` |
| `templates/.gitattributes` | merged into `.gitattributes` | LF line endings for the scripts |
| `templates/.editorconfig` | merged into `.editorconfig` | Four spaces and indented `case` branches, which shfmt also reads |

For Python, Go and Java, start from the entrypoint in `${CLAUDE_PLUGIN_ROOT}/skills/starting-a-repository/references/<language>/entrypoint` instead: it is the same file with the commands already written for that language. The Dockerfile beside it copies the library along with the entrypoint, because the entrypoint sources it.

`lib.sh` ends with the MIT notice of the template it was adapted from. Leave the notice in place.

## Writing the commands

1. Change only the block between `# ---- commands` and `# ---- end of commands`. Everything outside it is the same in every repository, which is what makes `./entrypoint` predictable. If something outside the block seems wrong, fix the plugin's template, not one copy.
2. A command that hands over to another program `exec`s it, so signals reach that program and its exit code is the entrypoint's.
3. `test` takes an optional layer, `unit`, `integration` or `e2e`, and rejects any other with exit code 64.
4. Everything a machine needs goes in `checks`, as one `step` each, in the order setup has to do them: a description, a check, a fix or `''`, what to do by hand or `''`, then any checks it needs first. A check succeeds or fails and prints nothing. A fix may ask, such as signing in, since only `setup` runs it. Anything no script can do, such as connecting to a VPN, has no fix and says what to do by hand. `doctor` runs the steps and reports; `setup` runs them and fixes; neither needs changing. Something nice to have that nothing depends on is a `recommend`, which warns and never fails.
5. `check` starts with `shellcheck entrypoint scripts/*`, so every script is checked with the repository's ShellCheck settings.
6. Run each command once, and each once with a wrong argument, before saying the entrypoint is done. `./entrypoint check` has to pass.

## Writing another script

Copy `scripts/example`, then change its usage, its options and `main`. Keep the traps, `script_init`, `parse_params` and the sourcing guard at the bottom, which lets a test source the script and call its functions.

## How the scripts are written

`${CLAUDE_SKILL_DIR}/references/shell.md` has the conventions and why each exists: bash 3.2, the top of a script, the traps, where a script runs from, options and help, exit codes, output, portable tools, temporary files, locks and cron mode. Read it before changing a template or writing anything the templates do not show.
