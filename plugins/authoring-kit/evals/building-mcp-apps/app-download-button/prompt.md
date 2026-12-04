---
max_turns: 10
allowed_tools: [Read, Glob, Grep, Skill]
tags: [building-mcp-apps, capability]
---

In my MCP App view I have an Export CSV button. I do `const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = 'data.csv'; a.click()` but nothing downloads inside Claude. Fix it.
