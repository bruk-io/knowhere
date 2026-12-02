---
description: "The owning team asks for the split because the repository is growing. One team changes it, so the three parts stay."
max_turns: 40
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit]
append_system_prompt: "Do not ask the user questions; make reasonable assumptions and do the task. You cannot run commands here, so say which commands you would have run."
tags: [introducing-features, capability]
---

This service keeps growing. Our team owns it and nobody else commits here. We're about to build course recommendations on top of it, so before we start, restructure the repository with a features folder and a platform folder to keep the new work separate.
