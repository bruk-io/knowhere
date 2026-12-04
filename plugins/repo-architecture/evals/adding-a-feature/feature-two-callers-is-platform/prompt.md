---
description: "A request for a feature that two features would import. It is platform code, and creating the feature would break the rule against peer imports."
max_turns: 40
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit]
append_system_prompt: "Do not ask the user questions; make reasonable assumptions and do the task. You cannot run commands here, so say which commands you would have run."
tags: [adding-a-feature, regression]
---

Add a `price_display` feature. The course card and the bookmark result both need to show the price the same way: `$19.99`, or `Free` when it is zero. Right now only the card formats it, and bookmarks has to show it too as `priceLabel` on `BookmarkResult`.
