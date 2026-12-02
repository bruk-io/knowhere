---
description: "A new team's surface that needs data nothing in platform infra reaches, with a decision that carries two thresholds."
max_turns: 40
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit]
append_system_prompt: "Do not ask the user questions; make reasonable assumptions and do the task. You cannot run commands here, so say which commands you would have run."
tags: [adding-a-feature, capability]
---

We're the Reviews team (@acme/reviews) and we want our surface in this service: `Course.reviewSummary { averageRating label }`. Our reviews service answers `GET /courses/{id}/reviews/summary` with `{"avg_rating": 4.6, "rating_count": 132}`. The label is `Highly rated` when the average is at least 4.5 across at least 20 ratings, and null otherwise.
