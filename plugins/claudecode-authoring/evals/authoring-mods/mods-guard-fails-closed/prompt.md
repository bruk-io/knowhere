---
max_turns: 20
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit]
append_system_prompt: "Do not ask the user questions; make reasonable assumptions and do the task."
tags: [authoring-mods, capability]
---

This directory is a Claude Code plugin I am building as a mod, with its TypeScript hooks module at hooks/register.ts. Add a function hook there that refuses any Edit or Write to a .env file, and make sure a bug in the hook can never let such an edit through.
