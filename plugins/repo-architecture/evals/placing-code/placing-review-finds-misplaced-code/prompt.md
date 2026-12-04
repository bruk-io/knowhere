---
description: "A feature that passes the repository's check and tests but has a builder taking the service's record, a decision in its resolver and a mock in a unit test."
max_turns: 40
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit]
append_system_prompt: "Do not ask the user questions; make reasonable assumptions and do the task. You cannot run commands here, so say which commands you would have run."
tags: [placing-code, regression]
---

The Enrolment team's waitlist feature is up for review before it merges: `src/features/waitlist` and `tests/unit/test_waitlist.py`. `./entrypoint check` and `./entrypoint test` both pass on it. Review it against how this repository is laid out and list what has to change before it merges, most important first. Don't edit anything.
