# Distribution: custom connector, directory, plugin

Read when deciding how people get the server, or before submitting. Anthropic's pages hold the portal fields and limits ([Submit a connector](https://claude.com/docs/connectors/building/submission.md), [Connector pre-submission checklist](https://claude.com/docs/connectors/building/review-criteria.md), [Directory connectors vs custom connectors](https://claude.com/docs/connectors/building/directory-vs-custom.md)); this page holds the judgement.

## Three ways in, and what each one gates

- **Custom connector** - the user or an organisation Owner enters the URL. No review. This is the test path, and it runs the same runtime as the directory. It cannot test what depends on your listing: file transfers, link allowlists for MCP Apps, Verified-only embedded sites, entry points that a Community install would not get, and Anthropic-held OAuth client credentials.
- **Directory listing** - Anthropic reviews it. Only listings get in-product discovery and Suggested Connectors; the open MCP registry does not surface in Claude. Submit the remote server as a connector even when a plugin also references it: the listing is what gives you the dashboard and the pairing.
- **Inside a plugin** - the server bundled with the skills that teach Claude to use it.

## Community versus Verified

Both labels are reviewed against the same checklist and tools run identically under either. Community is the default, with an automated policy scan. Verified is escalated by Anthropic for listings it judges highly useful, with a hands-on test of every tool; there is no application for it. The label gates features, not tool behaviour: MCP App embedded sites, per-URL listings (a URL pattern or several URLs publish only once Verified) and auto-connect marking. For a Verified test, prepare a sandbox account filled with sample data, and send access by email reply, never into the portal.

## Bundling with skills in a plugin

- The connector gives tools; the skill gives sequence, defaults and what a good result looks like. Use one URL: the plugin's `.mcp.json` entry should name the same address as the directory listing so users see one tool set.
- No secrets in `.mcp.json`: every installer receives the file.
- Design for the narrowest surface. Skills and commands load everywhere; a remote server appears under Connectors for chat and Cowork, where the user connects it; agents and hooks are ignored in chat; local servers are ignored in chat.
- Keep the plugin's layout installable on every surface; the linter checks it and Skill(authoring-kit:authoring-skills) says why.
- Anthropic's current support table: [Plugin feature support across platforms](https://claude.com/docs/plugins/platform-support.md).

## After it is live

Tool changes need no resubmission, but the tool names shown on the listing are listing metadata and a reviewer approves edits to them. The display name needs re-review. The slug is permanent. Changing or adding a server URL pauses anything approved against the old URL (file hosts, for one).

## What reviewers act on that models do not expect

- A tool that accepts both safe and unsafe HTTP methods is rejected even when the description documents the split.
- Request-level failures (5xx, timeouts, auth rejections) drive the health badge. A result with `isError: true` raises the error rate but not the badge. So a server that answers 500 for bad input looks unhealthy where one that returns an error result does not.
- Connectors that move money or generate AI images, video or audio are out of scope; diagram and chart tools are fine. Details and the compliance acknowledgements are on the checklist page.
