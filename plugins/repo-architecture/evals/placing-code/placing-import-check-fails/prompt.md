---
description: "Domain imports an infra record and the check reports it. The repair is to re-place the conversion, not to move, hide or excuse the import."
max_turns: 40
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit]
append_system_prompt: "Do not ask the user questions; make reasonable assumptions and do the task. You cannot run commands here, so say which commands you would have run."
tags: [placing-code, regression]
---

`./entrypoint check` fails on my branch after I simplified the course builder to take the parsed record. The tests pass. Fix it.

```
Contracts: 5 kept, 2 broken.

Rule 3: platform domain and infra never import each other
---------------------------------------------------------

domain is not allowed to import infra:

- domain.course -> infra.course (l.6)


Rule 3: a feature's domain imports only domain
----------------------------------------------

features.bookmarks.domain is not allowed to import infra:

-   features.bookmarks.domain.bookmark -> domain.course (l.6)
```
