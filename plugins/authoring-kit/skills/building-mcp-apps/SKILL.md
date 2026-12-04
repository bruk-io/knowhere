---
description: 'Use when adding, reviewing or debugging an MCP App (a ui:// view) on a server used by Claude: registering the tool and resource, where the _meta goes, the view talking to Claude, tool results, an app that renders nothing or only on iOS. Claude gets this wrong from memory: puts csp and domain on the tool instead of the resources/read content item, sets handlers after connect, returns no text content, uses OpenAI-era keys and MIME type, and trusts resource_link downloads. Load before building or advising on one.'
---

# Building an MCP App for Claude

An MCP App is a tool linked to an HTML resource that Claude renders in a sandboxed frame; the view talks to the host over the MCP Apps extension. The extension is an open standard, so the first rule is to build on its portable core and isolate anything specific to Claude behind a capability check and a working fallback. How the view should look and behave visually: Skill(authoring-kit:designing-mcp-apps). Sign-in, tool design and the server underneath: Skill(authoring-kit:authenticating-mcp-servers), Skill(authoring-kit:designing-mcp-tools), Skill(authoring-kit:building-mcp-servers).

Authorities: Anthropic's [Get started with MCP Apps](https://claude.com/docs/connectors/building/mcp-apps/getting-started.md) and its sibling pages, and the extension itself ([ext-apps repository](https://github.com/modelcontextprotocol/ext-apps) and its specification, stable at the time of writing, with a draft that moves). Method names below were checked against the SDK source on 2026-12-04. Versions, limits, the full list of blocked types and the organisation gates are on Anthropic's pages and linked, not copied.

## The portable core

- **Register through the helpers where they exist.** In TypeScript, `registerAppTool` and `registerAppResource` from the server entry of `@modelcontextprotocol/ext-apps` write the tool's link to the view in the current key and the older flat key, and set the MIME type; hand-rolled `registerTool` usually misses one. In Python there is no helper: set `meta={"ui": {"resourceUri": ...}}` on the tool and `mime_type="text/html;profile=mcp-app"` on the resource ([python-server](../building-mcp-servers/references/python-server.md)), then run `appcheck.py meta` to confirm the link. The view itself is JavaScript either way.
- **MIME type is `text/html;profile=mcp-app`.** Not `text/html`, and not the `text/html+skybridge` of the OpenAI Apps SDK. The link is `_meta.ui.resourceUri` with a `ui://` URI (only the scheme is fixed).
- **`csp`, `permissions`, `domain` and `prefersBorder` belong on the content item that `resources/read` returns.** Not on the tool, and not only on the registration config. Claude ignores `_meta.ui` on the `resources/list` entry when the content item has one. On the tool, `csp` and `permissions` are invalid.
- **In the view: build `new App(...)`, assign every handler (`ontoolinput`, `ontoolresult`, host-context changes), then `await app.connect()`.** Handlers set after connect miss events that already fired, and a missing `connect()` is the usual cause of "the tool ran but the app is invisible". Let the SDK pick the transport; call `connect()` with none.
- **Return text and structure.** Every UI-linked tool returns a meaningful `content` text block as well as `structuredContent`. Text-only surfaces (Claude Code never renders the view) read `content`, and once `structuredContent` exists Claude Code feeds the model that JSON instead.
- **Keep the first result small.** Above roughly the hosted ceiling (see the build page), with code execution on, Claude writes the result to a file and the view receives a pointer, never hydrates and nothing errors. Return identifiers and previews, and fetch the rest with `app.callServerTool`.
- **App-only helper tools** get `_meta.ui.visibility: ["app"]`; visibility is a hint, never secrecy.
- **Declare what the page loads.** The default content-security policy denies everything: list each origin in the right `csp` list (fetch and sockets, scripts and styles and images and fonts, nested frames), or bundle the whole page into one file, which Anthropic prefers to a CDN entry in production. Details: [references/sandbox-and-domains.md](references/sandbox-and-domains.md).
- **Treat tool results and messages as untrusted** both ways: render with text nodes, validate the origin of any relayed message.
- **Use the SDK's `App` class, not a hand-rolled message bridge:** a bridge drops the keep-alive and teardown messages.

## What belongs to Claude, not the spec

Behind a capability check and a fallback: asking Claude to open a side panel, the app's own tools, entry points on the Artifacts page, the sandbox domain format, downloads from the sandbox, sending a message, opening links with confirmation. How each behaves and its traps: [references/claude-features.md](references/claude-features.md). Anthropic says plainly that some are not in the specification or the SDK's types and are limited to some organisations.

## What Claude gets wrong from memory

- **Package line.** Assume `@modelcontextprotocol/ext-apps` 2.x for the view (bundled into the one HTML file) and `mcp` 2.x on the Python server. A TypeScript server on ext-apps 2.x needs the split `@modelcontextprotocol/server` and client packages and zod 4.2 or later ([sdk-v2](../building-mcp-servers/references/sdk-v2.md)). Anthropic's quickstart pins 1.x with the v1 package; the view-side wire protocol is the same, but never mix import styles and do not copy a version number from a page.
- **`registerAppTool` (server) versus `app.registerTool` (inside the view).** Different things, different shapes.
- **Names that do not exist:** `ui/request-teardown` (it is `ui/resource-teardown`), `ui/initialized` (it is a notification, `ui/notifications/initialized`), `window.openai`, `openai/outputTemplate`, snake_case `csp` keys. The OpenAI migration map is on the ext-apps site; link it.
- **`resource_link` in a download.** The SDK and spec allow it; Claude refuses link-only requests.
- **Importing the SDK by bare name** in an unbundled module script: it will not resolve. Bundle (a single-file build works), or use the prebuilt bundle.
- **Expecting data on load.** It arrives by callback after connect.
- **Putting a localhost server in front of claude.ai.** Claude reaches connectors from Anthropic's infrastructure. A local server (desktop config) cannot use the sandbox domain, embedded sites, entry points or app tools; use a tunnel and a custom connector, with auth on.
- **Assuming a custom connector tests everything.** Claude may mark an open app Unverified for a custom connector (not a server fault, and not shown to people who install a listing). Embedded-site origins, link allowlists and entry points for a listing depend on the listing and its label: Skill(authoring-kit:building-mcp-servers) has the distribution table.
- **MCP-UI.** Claude is an MCP Apps host. Use MCP-UI's `createUIResource` only to serve hosts without MCP Apps support; it is the legacy path, and the project itself says MCP Apps is the standard.

## Check it

`appcheck.py meta` probes a server (tool list and each view's resource) and `appcheck.py html` lints the HTML offline; each check says why it exists and what it cannot see. `appcheck.py domain` prints the sandbox domain for a connector URL. Then test as a custom connector over a tunnel.

```
python3 "${CLAUDE_PLUGIN_ROOT}/skills/building-mcp-apps/scripts/appcheck.py" meta https://your-server.example.com/mcp
python3 "${CLAUDE_PLUGIN_ROOT}/skills/building-mcp-apps/scripts/appcheck.py" html path/to/view.html
python3 "${CLAUDE_PLUGIN_ROOT}/skills/building-mcp-apps/scripts/appcheck.py" domain https://your-server.example.com/mcp
```

For a view that renders nothing: the desktop app's developer mode shows the console (the app is the inner of two nested frames), and Safari's inspector shows the iOS web view. Anthropic's [Troubleshoot MCP Apps](https://claude.com/docs/connectors/building/mcp-apps/troubleshooting.md) lists the causes: invisible apps (no connect, zero height), results over the ceiling, iOS-only request failures, and domain errors.
