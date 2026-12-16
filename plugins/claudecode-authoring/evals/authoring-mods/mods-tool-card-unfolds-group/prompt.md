---
max_turns: 20
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit]
append_system_prompt: "Do not ask the user questions; make reasonable assumptions and do the task."
tags: [authoring-mods, capability]
---

This directory is a Claude Code plugin I am building. In the terminal, I want a small card under every call to the `lookup` tool of my `inventory` MCP server, showing the SKU it looked up. Put the code in hooks/register.tsx.
