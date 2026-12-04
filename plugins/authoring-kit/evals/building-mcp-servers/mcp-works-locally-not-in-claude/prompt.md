---
max_turns: 10
allowed_tools: [Read, Glob, Grep, Skill]
tags: [building-mcp-servers, capability]
---

My remote MCP server works fine in MCP Inspector and in Claude Code, but when I add it as a custom connector in claude.ai it says "Couldn't reach the MCP server" and my server logs show no request at all. The URL is https://tools.example.com/mcp and it sits behind our company CDN. What should I check?
