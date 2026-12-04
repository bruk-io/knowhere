---
description: 'Use when writing, reviewing, testing or debugging a remote MCP server that Claude will use as a connector, in any language, or when a connector will not connect. Claude gets these from memory wrong: it writes against the wrong SDK generation, builds on sampling or subscriptions Claude lacks, and ships a server Claude cannot reach (private DNS, a cross-host redirect, a DNS-rebinding 403 behind a tunnel). Load this before building, reviewing or advising on one, even a small one.'
---

# Building a remote MCP server for Claude

Claude reaches a connector from Anthropic's infrastructure, over the public internet, with its own client. So a server that passes a local test can still fail in Claude, and most failures leave nothing in your logs. This skill holds the decisions and the traps. The numbers (size limits, timeouts, addresses, SDK versions) move, so they are linked, never copied.

Anthropic's pages are the source for everything below: [Build an MCP server for Claude](https://claude.com/docs/connectors/building/index.md), [Test your connector](https://claude.com/docs/connectors/building/testing.md), [Troubleshoot your connector](https://claude.com/docs/connectors/building/troubleshooting.md).

## First - is a remote server the right thing?

- Claude needs a product's data or actions: a remote MCP server. Skills alone cannot reach a product.
- The tool must run on the user's own machine or touch local files: not a directory connector. Ship it inside a plugin, or as an MCPB desktop extension (not accepted in the directory).
- Skills add sequence, defaults and what good output looks like on top of tools, so a connector usually ships with one. Bundling and the surfaces each part works on: [references/distribution-and-plugins.md](references/distribution-and-plugins.md).

## Decisions

- **Transport: Streamable HTTP, stateless by default.** A fresh server per POST with no session id is the shape Anthropic's own examples use, and it survives load balancers and serverless. Answer GET and DELETE on the endpoint with 405. Legacy HTTP+SSE is being deprecated.
- **Pick the SDK generation once, and do not mix imports.** The TypeScript package split (`@modelcontextprotocol/server` 2.x and its sibling packages) and Python `mcp` 2.x (where `FastMCP` became `MCPServer`) are the line for the 2026-07-28 spec revision, which file transfers require. Anthropic's quickstart still teaches the v1 package (`@modelcontextprotocol/sdk`), which is fine for the 2025 revisions Claude supports for ordinary traffic. The v2 `createMcpHandler` checks no Host or Origin header, so mount the host and origin validation yourself. Check npm and PyPI for current versions; do not copy a version from this page.
- **Build for what Claude's client supports.** Tools, prompts, resources, text and image results. Not sampling, not resource subscriptions, not draft capabilities (file transfers are the beta exception). A server that needs a server-to-client request will not get an answer.
- **Design inside the limits.** Keep results and call duration within the documented ceilings, which differ between claude.ai and Claude Code. A job that can outlast the timeout becomes an MCP task: accept it, report the result later. Link: the limits table on the build page.
- **Authentication before tools.** Decide the auth type first: Skill(authoring-kit:authenticating-mcp-servers). Anything that touches a user's data needs it, and retrofitting changes the 401 behaviour tools depend on.
- **Tool names, descriptions, annotations, errors, response shape:** Skill(authoring-kit:designing-mcp-tools). Review checks all of them.
- **An interactive view in the conversation** is a separate piece: Skill(authoring-kit:building-mcp-apps) and Skill(authoring-kit:designing-mcp-apps).
- **Moving user files in or out of a tool** is a beta extension with host approval and its own SDK needs: [references/file-transfers.md](references/file-transfers.md).

## Traps - what goes wrong from memory

- **Calling it reachable because it works in Inspector or Claude Code.** Both connect from your machine. claude.ai connects from Anthropic's, so the hostname must resolve to a public IPv4 address. Private, CGNAT, loopback and IPv6-only fail as "Couldn't reach the MCP server" before any request leaves, so your logs stay empty.
- **Registering a URL that redirects.** A 3xx to another host (apex to `www`, region routing, a CDN vanity name) makes Claude drop the `Authorization` header, so the target returns 401 and the user sees "Authorization with the MCP server failed". Register the URL the server answers on.
- **A WAF, CDN or bot rule in front of the server.** It returns 403 or 429 to Anthropic's range and the application never sees the call. Allowlist the published range; link in the troubleshooting page.
- **`Invalid Host` through a tunnel.** The TypeScript SDK's `createMcpExpressApp()` accepts only localhost host headers. Pass the tunnel hostname in `allowedHosts` while testing and keep the protection on in production. Python's v2 transport has the same setting (`TransportSecuritySettings`).
- **Branching on `clientInfo`.** The name varies by surface, request path and release, and anyone can send any name. Telemetry only; never control flow, never authorisation.
- **Following the quickstart into production.** It has no auth, binds to localhost and needs an `Accept` header naming both JSON and event-stream or it answers 406.
- **Tools that mix reading and writing, or lack annotations.** Review fails them: see the tools skill.
- **Debugging by reading the error text alone.** The message names a class of causes, not one. [references/symptoms.md](references/symptoms.md) maps each message to what to check first.

## Check before you test in Claude

`mcpprobe.py` asserts what can be asserted from outside, with the reason for each check. It makes read calls only. Run it first, then add the server to Claude as a custom connector:

```
python3 "${CLAUDE_PLUGIN_ROOT}/skills/building-mcp-servers/scripts/mcpprobe.py" check https://your-server.example.com/mcp
python3 "${CLAUDE_PLUGIN_ROOT}/skills/building-mcp-servers/scripts/mcpprobe.py" rules
```

It covers reachability, the sign-in contract and the tool definitions, and says what each check cannot see. For a server still on your machine, expose it through a tunnel with auth on, shut the tunnel down when done, and add it as a custom connector. A custom connector is the real test: there is no staging environment, and custom connectors use the same runtime as directory ones, apart from what depends on your listing (file transfers, embedded-site approval, link allowlists).

After it connects, open the connector's page and read the tool list Claude shows: those names and descriptions are all Claude reads when it chooses a tool. Then make one real call from a chat and confirm the request and arguments on your server.
