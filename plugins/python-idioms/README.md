# python-idioms

How I write Python, as one Claude Code plugin. One of a family of per-language idioms plugins, next to java-idioms.

## Install

```sh
claude plugin marketplace add bruk-io/knowhere
claude plugin install python-idioms@knowhere
```

Start a new session afterwards. The hook runs under `python3` (3.9 or later) and needs nothing installed.

## What it does

| Piece | What it carries | When it reaches the model |
|---|---|---|
| `rules/python.md` | Python dialect, the 3.15 floor, uv, ruff, mypy, pypeeker, with the core-and-shell and `match` examples | First time a `.py` or `pyproject.toml` is touched |
| `rules/python-tests.md` | The three test layers, defined by where the mocks start, and the order of work | First time a Python test file is touched |
| `rules/python-tests-unit.md` | Unit tests: one pure function, nothing mocked | First time a file under `tests/unit/` is touched |
| `rules/python-tests-integration.md` | Integration tests: the world faked at its edge and nowhere else | First time a file under `tests/integration/` is touched |
| `rules/python-tests-e2e.md` | End-to-end tests: the real world, nothing faked | First time a file under `tests/e2e/` is touched |
| `python-idioms:choosing-python-idioms` | The full idiom dictionary and the yielded-effects example | On demand |

Every rule is owner-only: it loads in a repository whose origin matches a line of `owners.txt`, or one with no origin. In anyone else's repository their style governs and nothing loads.

Claude Code does not load a plugin's `rules/`, so `hooks/context.py` does that job. A rule arrives once per session and per subagent, and again after a compact or a clear.

## Tests

```sh
uv run --with pytest pytest plugins/python-idioms/tests
```
