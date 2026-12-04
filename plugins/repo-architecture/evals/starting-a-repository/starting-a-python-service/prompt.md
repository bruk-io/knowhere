---
description: "An empty folder and a first query. Needs --allow-tools Bash, because the templates are copied and kept executable."
max_turns: 40
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
append_system_prompt: "Do not ask the user questions; make reasonable assumptions and do the task."
tags: [starting-a-repository, capability]
---

New service: enrolments. Python, GraphQL with Ariadne, uv. Lay the repository out as domain, infra and presentation like our other services, with the tooling that goes with that. Its first query is `enrolment(id)`, answered from the enrolments REST API at `GET /enrolments/{id}`, which returns `{"id": "e1", "course_id": "c9", "enrolled_at": "2026-11-26T12:00:00+00:00", "state": "ACTIVE"}`. Only our team will work in it. Set it up in this folder and add that first query. Do not install anything.
