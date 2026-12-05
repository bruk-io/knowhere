# philosophy

How I build software, as principles, in one Claude Code plugin.

It stands alone. Nothing it loads names another plugin, so it works with or without the
rest of the knowhere family:

- **asdlc** carries the work loop: intents, specs, plans and tasks.
- **python-idioms** and **java-idioms** carry how each language is written.
- **repo-architecture** carries how a repository is laid out.
- **system-modelling** carries how a system is described in C4.
- **bruk-style** carries how I write.

## Install

It is published in the knowhere marketplace:

```sh
claude plugin marketplace add bruk-io/knowhere
claude plugin install philosophy@knowhere
```

The same two steps work inside Claude Code as `/plugin marketplace add bruk-io/knowhere`
and `/plugin install philosophy@knowhere`. Start a new session afterwards.

The hooks run under `python3` and need nothing installed. They are written for Python
3.9 and later.

## What it does

| Piece | What it carries | When it reaches the model |
|---|---|---|
| `constraints.md` | The principles that apply everywhere | Every session, printed by the hook |
| `rules/code-design.md` | Every choice tells the reader something | First time a source file is touched, in owner mode |
| `hooks/guard.py` | `git init` starts on `main` | Before a Bash call that runs `git init` |
| `docs/engineering-philosophy.md` | The reasoning | Never; the constraints point at it |

Claude Code does not load a plugin's `CLAUDE.md` or `rules/`, so `hooks/context.py` does
that job. A rule arrives once per session and per subagent, and again after a compact
or a clear.

The guard denies a `git init` without `-b main` unless git already defaults to `main`,
and says how to set that default once:
`git config --global init.defaultBranch main`. It is a guardrail, not a security
boundary: it fails open on anything it cannot read.

## Owner mode and guest mode

The hook decides the mode from the git origin of the repository holding the file being
touched, and says which mode the session started in on its first line.

- **Owner:** the origin matches a line in `owners.txt`, or the repository has no origin.
- **Guest:** everything else. The code rules are not loaded.

Edit `owners.txt` to add an organisation or a single repository. python-idioms keeps its
own copy, so the two can differ.

## Tests

```sh
uv run --with pytest pytest tests
```

The tests run the hooks as subprocesses against throwaway repositories and check the
cross-file references. To run the hooks under a specific interpreter, set `HOOK_PYTHON`.

`claude plugin validate --strict .` checks the manifests and the hook config.

## Remove

```sh
claude plugin uninstall philosophy@knowhere
```
