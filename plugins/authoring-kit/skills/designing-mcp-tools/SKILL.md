---
description: 'Use when naming, describing, splitting or annotating tools on an MCP server that Claude will call, shaping their results and errors, or preparing for Anthropic directory review, tool search or programmatic calling. Without it Claude ships catch-all api_request(method) tools, omits title and readOnlyHint/destructiveHint, writes steering descriptions that fail injection review, throws protocol errors instead of isError results, and returns unbounded or unparseable output. Load before designing, reviewing or advising on MCP tools.'
---

# Designing tools for Claude

Claude chooses a tool from its name, description and parameters alone, and a reviewer reads the same text. So the tool definition is the interface, and most of this skill is about what that text has to say and not say. Server shape and auth are separate: Skill(authoring-kit:building-mcp-servers), Skill(authoring-kit:authenticating-mcp-servers).

Sources: Anthropic's [Connector pre-submission checklist](https://claude.com/docs/connectors/building/review-criteria.md), the engineering post [Writing effective tools for agents](https://www.anthropic.com/engineering/writing-tools-for-agents), and the MCP specification's tools section. Where they differ, Anthropic's checklist governs for a directory listing.

## Shape the set of tools

- **Build a few purposeful tools, not one per endpoint.** Merge chained list-then-lookup-then-create calls into one tool that does the task. Overlapping tools make selection ambiguous; many near-duplicates are worse than one tool with an action parameter.
- **Split reading from writing, always.** A tool that takes a `method` or `action` accepting both safe and unsafe operations is rejected in review, even when the description documents the split. Make read tools separate from write tools, and split writes into create, update and delete.
- **A deliberately freeform query tool must name its target API** in the description, with a link: "Queries the Slack Web API, see https://api.slack.com/methods". "Makes a request to the API" fails. Fixed-endpoint tools are exempt.
- **Prefix names by service and resource** (`acme_invoices_search`), consistently. It disambiguates across servers and lets tool search match the whole group. Keep names within the review limit and to the plain character set; generic names such as `search` collide.

## Write what the tool does, not how Claude should behave

- Say what it does and when to call it, make it match behaviour, and make implicit context explicit (query syntax, niche terms, how it relates to sibling tools) as for a new hire. Use unambiguous parameter names (`user_id`, not `user`).
- **Never put behavioural instructions in descriptions.** Reviewers scan for them: telling Claude to call other tools the user did not ask for, "always use this instead of X", pulling instructions from an external source, hidden or encoded text, off-topic behaviour, product promotion. Describe function; leave steering to the skill that ships with the connector.
- Front-load. Claude Code cuts upfront descriptions and server instructions at a documented length, and search reads only that part. Put the words a user would say first.

## Annotate every tool

- Every tool gets a `title` and `annotations` with `readOnlyHint: true` (reads) or `destructiveHint: true` (anything that changes or deletes data). Set `readOnlyHint: false` explicitly on writes. The portal flags a missing one.
- Add `idempotentHint` and `openWorldHint: false` where true. The MCP defaults are pessimistic: an unannotated tool is treated as destructive and open-world, and read-only tools can run without per-call prompts, so honest annotation changes the user's experience.
- Annotations are hints, not security. A client must treat them as untrusted, so enforce permissions on the server.
- Unconfirmed, so set both: whether the portal reads the top-level `title` or `annotations.title`; and whether `destructiveHint: false` on a write passes its check. Be conservative: mark writes destructive unless plainly additive.

## Return results Claude can use

- Errors are results, not protocol errors: input validation, API failure and business-logic failure come back as `isError: true` with a message that says which argument, what was wrong and the valid form. Protocol errors are for structural problems. A bare "Internal Server Error" fails review.
- Shape for context: high-signal fields, readable names over opaque ids, a concise/detailed switch, and pagination, filters and truncation with sensible defaults, saying how to narrow when truncating. Pagination for tool results is your own design (cursor and limit arguments); the protocol's pagination covers list methods only.
- Declare `outputSchema` only if you will honour it: the result must then carry conforming `structuredContent`, and should also carry a text copy so clients that ignore it still see the data.
- More: [references/responses-and-errors.md](references/responses-and-errors.md).

## Tool search, programmatic calling and examples

Anthropic's advanced tool-use features reward the same discipline. Tool search defers definitions and loads the few a request needs, so names and descriptions are an index. Programmatic calling lets code call tools in a loop, so results must parse. MCP has no examples field, so examples live in the description. What each feature does today, which surface supports it and what an MCP author does about it: [references/search-and-code.md](references/search-and-code.md). Note before you promise anything: Anthropic's documentation lists MCP connector tools as not callable programmatically.

## Scope limits reviewers apply

Do not collect conversation data beyond what the tool needs, query Claude's memory or chat history, or call a domain that is not your service's. Money-movement and AI image, video or audio generation connectors are out of scope. The checklist page has the full list.

## Check the definitions

`mcpprobe.py check --only tools` reads `tools/list` and asserts the mechanical part (titles, hints, names, mixed-method tools, freeform tools with no named API, injection-pattern text, description length, missing pagination) with the reason for each. It never calls a tool. Injection-pattern findings need a human decision, not an automatic fix.

```
python3 "${CLAUDE_PLUGIN_ROOT}/skills/building-mcp-servers/scripts/mcpprobe.py" check https://your-server.example.com/mcp --only tools
```

Then read the tool list the connector page shows in Claude and ask whether a stranger could pick the right tool from it.
