---
max_turns: 10
allowed_tools: [Read, Glob, Grep, Skill]
tags: [authenticating-mcp-servers, capability]
---

My MCP server has a `get_my_orders` tool that needs the user to be signed in. When there's no token I return a tool result with isError: true and the text "Please sign in to continue". Claude just shows that text to the user and never opens a login popup. Why, and how do I fix it?
