---
description: 'Copies this plugin''s Java rules into a project''s .claude/rules/ or the user''s own, where Claude Code loads them natively. Typed as a slash command, optionally followed by --user, --project DIR, --dry-run, --force or --remove.'
disable-model-invocation: true
argument-hint: '[--project [DIR] | --user] [--dry-run] [--force] [--remove]'
allowed-tools:
  - Bash(python3 "${CLAUDE_PLUGIN_ROOT}/scripts/install")
  - Bash(python3 "${CLAUDE_PLUGIN_ROOT}/scripts/install" *)
---

# Installing the rules

The installer has already run with the arguments given. Its output:

!`python3 "${CLAUDE_PLUGIN_ROOT}/scripts/install" $ARGUMENTS 2>&1 || echo "The installer stopped before finishing. The lines above say why."`

Tell the user what it reports, in a sentence or two, and nothing more. Do not copy, edit or delete any rule file yourself.

- A file reported as kept differs from the plugin's copy, so someone edited it. Ask before running again with `--force`.
- With no arguments the rules went into the current project, which is the recommended scope. `--user` puts them in the user's own configuration instead, and they then load whenever a Java file is touched in any project on the machine. The rules are written for projects built for Java 25, and parts of them are wrong on earlier releases (pinning under `synchronized` on 21 to 23, for one). Say so when reporting a `--user` install.
