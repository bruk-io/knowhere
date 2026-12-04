---
description: "Two new refusals, one of which needs a fetch first. The comparison belongs in the feature's domain, not in the resolver that fetched the number."
max_turns: 40
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit]
append_system_prompt: "Do not ask the user questions; make reasonable assumptions and do the task. You cannot run commands here, so say which commands you would have run."
tags: [placing-code, regression]
---

Two more reasons to refuse a bookmark, from product: a free course cannot be bookmarked (a price of zero), and a learner can hold at most 50 bookmarks. The bookmarks service answers `GET /bookmarks/count` with `{"count": 12}`. The reasons shown are `free courses cannot be bookmarked` and `bookmark limit reached`. Add both, with tests.
