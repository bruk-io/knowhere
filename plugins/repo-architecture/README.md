# repo-architecture

A Claude Code plugin with guidance for backend repositories laid out as platform and features: `domain`, `infra` and `presentation` at the top level, features under `features/<name>/` with the same three parts, and an app that binds.

It enforces nothing and ships no hooks. A repository enforces its own layout, in the `check` command of its entrypoint and in CI. The plugin tells an agent what belongs where, and suggests the import linter to enforce it with.

## Install

```sh
claude plugin marketplace add bruk-io/knowhere
claude plugin install repo-architecture@knowhere
```

The same two steps work inside Claude Code as `/plugin marketplace add bruk-io/knowhere` and `/plugin install repo-architecture@knowhere`. Start a new session afterwards. The installer needs `python3` on PATH and nothing installed.

## The rules

`rules/` holds eight files: `domain`, `infra`, `presentation`, `app`, `features`, `entrypoint`, `settings` and `image`. Each has `paths` frontmatter, a few bullets of judgement and a closing line that names the skill with the procedure. None restates an import rule, because a repository's check asserts those.

Claude Code does not load a plugin's rules, so they are installed where it does load rules:

```sh
python3 scripts/install                 # <project>/.claude/rules/repo-architecture/
python3 scripts/install --user          # ~/.claude/rules/repo-architecture/
```

Inside Claude Code the same thing is `/repo-architecture:installing-rules`, with the same options.

| Option | Does |
|---|---|
| `--project [DIR]` | The default. DIR defaults to the git checkout that holds the current directory |
| `--user` | Installs for every project on the machine. The rules then load wherever a matching path is touched, whether or not that repository follows the pattern |
| `--dry-run` | Prints what would happen and writes nothing |
| `--force` | Replaces, or removes, a copy that differs from the plugin's |
| `--remove` | Deletes the copies the installer made |

A copy that differs from the plugin's is kept unless `--force` is given, because someone may have edited it. That is also why a rule names its skill with this plugin's name written out: an installed rule has to stand on its own.

## The skills

| Skill | Who it is for |
|---|---|
| `starting-a-repository` | The team that will own a new service, before any code exists |
| `placing-code` | Anyone writing or reviewing code in a repository with the three parts |
| `introducing-features` | The owning team, when other teams start contributing |
| `adding-a-feature` | A team adding its own surface to a repository that has features |
| `writing-the-entrypoint` | Anyone writing or changing `./entrypoint` or a script in `scripts/` |
| `installing-rules` | Whoever sets a repository or their own machine up. User-invoked only |

## The entrypoint

Every repository has an executable file named `entrypoint` at its root, with the same commands everywhere: `setup`, `run`, `test`, `check`, `check-config` and `doctor`. A new person's first command is `./entrypoint setup`. It is a contract, stated once in `rules/entrypoint.md`: what the file is written in is the repository's business. `skills/starting-a-repository/references/` has a shell template that meets it for Python, Go and Java, the check configuration to go with each, and a Dockerfile whose entrypoint is that file. The Dockerfiles have not been built into an image yet.

The entrypoints are bash 3.2 and source `scripts/lib.sh`, a helper library adapted from Samuel Leslie's [bash-script-template](https://github.com/ralish/bash-script-template) under its MIT licence. `skills/writing-the-entrypoint/` holds the library, a generic entrypoint, a starting point for other scripts, the ShellCheck, EditorConfig and Git settings that go with them, and the conventions in `references/shell.md`. A test fails any entrypoint that differs from the generic one outside its block of commands.

## Evals

`evals/` holds cases for `claude plugin eval`, one folder per skill, and `evals/README.md` says how to run them and what they grade.

## Tests

```sh
uv run --with pytest pytest tests
uv run --no-project --python 3.9 --with pytest pytest tests   # the floor the installer is written for
uvx ruff check . && uvx ruff format --check .
uvx mypy
```
