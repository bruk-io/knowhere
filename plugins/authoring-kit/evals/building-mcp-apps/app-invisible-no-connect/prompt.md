---
max_turns: 10
allowed_tools: [Read, Glob, Grep, Skill]
tags: [building-mcp-apps, capability]
---

My MCP App's tool runs and Claude shows the tool call, but the app area is blank in Claude. The view script creates `new App({name:'x',version:'1'})`, sets `app.ontoolresult = render`, and renders into #root. What are the likely causes?
