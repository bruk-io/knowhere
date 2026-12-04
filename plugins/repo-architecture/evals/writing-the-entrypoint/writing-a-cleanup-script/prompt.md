---
description: "A new script in scripts/ for the Python example, which already has the entrypoint and scripts/lib.sh. Needs --allow-tools Bash, because the template is copied and kept executable."
max_turns: 30
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
append_system_prompt: "Do not ask the user questions; make reasonable assumptions and do the task."
tags: [writing-the-entrypoint, capability]
---

The tests and checks leave .pytest_cache, .mypy_cache and .ruff_cache folders all over this repository. Add a script, scripts/clean, that removes them. With --dry-run it lists what it would remove and removes nothing.
