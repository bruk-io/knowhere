---
description: "A refusal that needs the current time, in Java. The time is read where the app binds it and reaches domain as a value; domain never calls Instant.now()."
max_turns: 40
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit]
append_system_prompt: "Do not ask the user questions; make reasonable assumptions and do the task. You cannot run commands here, so say which commands you would have run."
tags: [placing-code, capability]
---

From product: a learner cannot enrol in a course that has already ended. The reason shown is `the course has ended`. Add it, with tests.
