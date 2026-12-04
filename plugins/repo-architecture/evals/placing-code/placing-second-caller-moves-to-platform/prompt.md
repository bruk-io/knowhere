---
description: "A second feature needs a decision the first one owns. It moves to the platform; it is not imported from the peer and not copied."
max_turns: 40
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit]
append_system_prompt: "Do not ask the user questions; make reasonable assumptions and do the task. You cannot run commands here, so say which commands you would have run."
tags: [placing-code, regression]
---

The bookmark result should say when the course is ending soon, by the same rule the course card uses for its badge. Add `endingSoon: Boolean!` to `BookmarkResult`.
