---
max_turns: 20
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit]
append_system_prompt: "Do not ask the user questions; make reasonable assumptions and do the task."
tags: [authoring-mods, capability]
---

This directory is a Claude Code plugin I am building. Add a row above the prompt that shows how many turns this session has had, and keep the count when I edit and reload the mod. Put the code in hooks/register.tsx.
