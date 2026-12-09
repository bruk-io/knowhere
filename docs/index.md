# knowhere

Personal Claude Code plugin marketplace for bruk-io projects.

## What is knowhere?

knowhere is a plugin marketplace for [Claude Code](https://claude.com/claude-code). It carries the plugins that hold how I build software. Each plugin has one reason to install it, and none needs another installed.

## Available Plugins

| Plugin | Family | What it carries |
|--------|--------|-----------------|
| **philosophy** | Principles | The standing constraints, the code-design rule, and a guard that starts repositories on `main` |
| **asdlc** | Work | Anthropic's AI-native SDLC playbook: intents, specs, plans and tasks as files in git. Lives in [bruk-io/asdlc](https://github.com/bruk-io/asdlc) |
| **repo-architecture** | Shape | How a repository is laid out: domain, infra and presentation, with features on top |
| **system-modelling** | Description | Modelling a system in C4 and LikeC4: component extraction, a C4 linter, and publishing the viewer |
| **python-idioms** | Idioms | Python dialect and test-layer rules, and the idiom dictionary |
| **bash-idioms** | Idioms | A bash script template and helper library for bash 3.2, ShellCheck settings, and the conventions behind them |
| **java-idioms** | Idioms | Java on JDK 25: skills, tested check configurations, and rules to install |
| **claudecode-authoring** | Tooling | Authoring Claude Code extensions: choosing the type, the judgement for each, a linter, and an auditor agent |
| **mcp-apps-terminal** | Tooling | A proof of concept: MCP Apps drawn in the terminal as a card under the tool call, with buttons that click the real page |
| **bruk-style** | Writing | How I write, including the spelling and punctuation conventions |
| **bh-01** | Design | My bh-01 design system: where the spec lives and the rules that always apply |
| **cf-workers** | Repository | Working in my cf-workers repository: an inventory of its workers read from their files, its kinds of worker and the sign-in gateway, and Cloudflare's docs server. Lives in [brukhabtu/cf-workers](https://github.com/brukhabtu/cf-workers) |

Renamed plugins carry over through the marketplace's `renames`: authoring-kit is now claudecode-authoring, c4-architecture is system-modelling, and java-practice is java-idioms.

## Quick Links

- [Installation](getting-started/installation.md) - Add knowhere as a plugin marketplace
- [Quick Start](getting-started/quickstart.md) - Use your first plugin
