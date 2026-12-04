---
description: "Another team will contribute regularly. The owning team adds the features folder, the owners and the check, and moves nothing."
max_turns: 40
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit]
append_system_prompt: "Do not ask the user questions; make reasonable assumptions and do the task. You cannot run commands here, so say which commands you would have run."
tags: [introducing-features, capability]
---

The Catalogue team (@acme/catalogue) wants to add a course card to this service, and they will keep changing it after that. We are @acme/learn-platform and we own the repository. Get it ready for them: make the change on our side, and leave building the card to them.
