# Installation

## Requirements

- [Claude Code](https://claude.com/claude-code) CLI installed
- `python3` on PATH: the hooks in philosophy, python-idioms and claudecode-authoring run under it, 3.9 or later, with nothing to install

## Add the Marketplace

```bash
claude plugin marketplace add bruk-io/knowhere
```

Inside Claude Code the same step is `/plugin marketplace add bruk-io/knowhere`.

## Install Plugins

Install the ones you want. None depends on another.

```bash
claude plugin install philosophy@knowhere
claude plugin install python-idioms@knowhere
claude plugin install bruk-style@knowhere
```

Start a new session afterwards.
