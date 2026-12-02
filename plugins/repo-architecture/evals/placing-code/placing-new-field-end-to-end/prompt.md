---
description: "A new field from the source to the graph, where the surrounding code already shows the way."
max_turns: 40
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit]
append_system_prompt: "Do not ask the user questions; make reasonable assumptions and do the task. You cannot run commands here, so say which commands you would have run."
tags: [placing-code, regression]
---

The courses service now returns the instructor on a course, as `"instructor": {"display_name": "Ada Okafor"}`. Expose it in the graph as `Course.instructorName`.
