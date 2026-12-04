---
max_turns: 10
allowed_tools: [Read, Glob, Grep, Skill]
tags: [authenticating-mcp-servers, capability]
---

I'm adding OAuth to my MCP server's authorization server. It works from claude.ai but Claude Code fails with redirect_uri mismatch. I registered https://claude.ai/api/mcp/auth_callback and http://127.0.0.1:3118/callback. What do I change?
