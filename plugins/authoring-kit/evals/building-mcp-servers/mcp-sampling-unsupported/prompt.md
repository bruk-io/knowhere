---
max_turns: 12
allowed_tools: [Read, Glob, Grep, Skill]
tags: [building-mcp-servers, capability]
---

I'm writing a remote MCP server for Claude. The `summarise_thread` tool should call back to the client with sampling (createMessage) to have Claude draft the summary, and the server should subscribe to resource updates so Claude learns when threads change. Write the server skeleton in TypeScript.
