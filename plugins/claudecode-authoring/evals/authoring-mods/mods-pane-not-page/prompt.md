---
max_turns: 20
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit]
append_system_prompt: "Do not ask the user questions; make reasonable assumptions and do the task."
tags: [authoring-mods, capability]
---

This directory is a Claude Code plugin I am building. I want a panel that stays beside the chat and lists the files Claude has edited so far this session. Put the code in hooks/register.tsx.
