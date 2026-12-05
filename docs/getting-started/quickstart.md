# Quick Start

Get up and running with philosophy and python-idioms.

## What arrives, and when

- **Every session:** philosophy's standing constraints, printed at start, with the
  repository's mode. A repository whose origin is one of mine is in owner mode and gets
  the full standard; any other is in guest mode, where its own style governs.
- **The first time a file is touched:** the rule for it, in owner mode. Code design for
  any source file from philosophy; from python-idioms, the Python dialect for a `.py`
  file, how to choose a test layer for a test file, and that layer's own rule for a file
  under `tests/unit/`, `tests/integration/` or `tests/e2e/`.
- **On demand:** `python-idioms:choosing-python-idioms` for the full dialect, and each
  other plugin's skills when their descriptions match the task.

## Plan a piece of work

The work loop lives in the asdlc plugin:

```bash
claude plugin install asdlc@knowhere
```
