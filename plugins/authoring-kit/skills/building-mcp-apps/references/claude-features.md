# Claude-specific MCP App features

Each section: the decision, then the trap. Anthropic's page for each holds the limits, the blocked-type lists and the organisation gates, so they are not copied here; method names were checked against the SDK source on 2026-12-04 and Anthropic's pages target a slightly older SDK line. Where the SDK and Claude differ, Claude's page governs for behaviour. Everything here is limited to some organisations or conversations (the unified Claude experience), so feature-detect.

## Messages to Claude - [Send messages](https://claude.com/docs/connectors/building/mcp-apps/send-messages.md)

- Send with the SDK's message call (text blocks only) from a real user gesture, never on load or a timer, and never retry in code. Claude refuses rapid messages and refuses for a while after the user declines.
- "No error" means maybe not read yet: Claude may place the text in the composer or ask the user to allow it. A rejection (the SDK's default timeout) means unknown, not not-sent; the message can still arrive. Keep the button enabled.
- Claude rejects text over a length, blank text, invisible characters (outside some scripts and emoji) and long runs of newlines or spaces; the page has the exact rules.

## Downloads from the sandbox - [Download files](https://claude.com/docs/connectors/building/mcp-apps/download-files.md)

- `<a download>`, `blob:` and `data:` do nothing in the sandbox. Use `app.downloadFile` with embedded `text` or `blob` content, after checking the host capability for it, with a timeout longer than a person's dialog takes (the SDK default is shorter).
- Send one request at a time: a second while the dialog is open makes one end as an error.
- Refused, cancelled, closed and failed all come back as `isError: true`; you cannot tell them apart. A blocked extension refuses the whole request with no dialog. File names: literal spaces, no percent-encoding.
- A "method not found" error means this surface has no downloads; feature-detect, do not only catch.

## Opening links - [External links](https://claude.com/docs/connectors/building/mcp-apps/external-links.md)

- Open links from a real click. Design for the confirmation modal: only a directory listing's declared "Allowed link URIs" skip it, and only after a user gesture. A custom or local connector always shows it. A bypassed success does not prove a tab opened.

## The app's own tools - [App tools](https://claude.com/docs/connectors/building/mcp-apps/app-tools.md)

- Let Claude act on what is on screen by registering tools in the view (`app.registerTool`, SDK 1.7 or later, with a schema object, not a bare shape or JSON Schema, or the view's whole tool list errors and every tool vanishes). Register before connect, or use the list and call handlers with the list-changed capability declared.
- Keep each tool's name, title, description and input schema constant; put changing values in results. The user's "Always allow" is keyed on the definition and resets when it changes.
- Write the first line of each description to stand alone: Claude sees the name and that line in its list.
- Return what Claude needs in a text block; structured content is read only when there is no text at all, and any non-text block suppresses it. Return recoverable errors as a normal result saying what to change; an error result may not carry your message through.
- Finish within Anthropic's response limit (time spent waiting for the user's approval does not count); for longer work, start it and offer a status tool.
- Testing is narrow: a remote custom connector, in the unified experience on the web, permission on Manual, and ask for the app in the first message and the change in the second. Tools of a view reach Claude with the next message, and local servers' views are never called.

## Entry points - [Entry points](https://claude.com/docs/connectors/building/mcp-apps/entry-points.md)

- To appear on the Artifacts page, mark the tool as a global entry point in its `_meta` under the OpenAI-style key `openai/ui` (not a `ui` key, and with no ext-apps spec behind it). Every input optional (Claude opens the view with `{}` and no conversation), a title set, `model` visibility not excluded, and fullscreen supported.
- A tool name containing `__`, `..`, `._` or `_.` is listed but cannot be opened. Changes take up to about two hours; refreshing the connector's tool list forces it for your account.
- Installs from a Community listing never get entry points even when your own copy by URL does.

## One live copy - [Supersede older instances](https://claude.com/docs/connectors/building/mcp-apps/instance-supersession.md)

- Every tool call mounts a new frame and no host call unmounts the old ones. If the widget is one piece of state (an editor, a board), elect the newest: the server stamps a creation time and sequence in the structured result, the widget broadcasts on a channel, and older copies grey out and return early from messages and context updates. Never compare a client clock to a server stamp.
- A fixed `ui.domain` shares one origin across every conversation and tab, so scope the channel name with your own per-connection key.
- On iOS a rehydrated stored conversation has no tool id in the host context, so a storage key built on it fails.
