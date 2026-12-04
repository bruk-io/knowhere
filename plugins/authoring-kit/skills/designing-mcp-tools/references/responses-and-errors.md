# Responses and errors

Judgement behind "return results Claude can use". Review requires "reasonably sized" responses and actionable errors; the rest is Anthropic's engineering guidance ([Writing effective tools for agents](https://www.anthropic.com/engineering/writing-tools-for-agents)) and the MCP tools specification, which is not a review rubric.

## Errors: two channels, one rule

- **Protocol errors** (JSON-RPC: unknown tool, malformed request) are for structure. **Everything the model can act on** (bad input, API failure, business rule, not found, rate limited) is a normal result with `isError: true`, because clients feed those to the model so it can correct itself.
- Make the text a fix. Say which argument, what was wrong and a valid example. The specification's own example is "Invalid departure date: must be in the future. Current date is 08/08/2025." No tracebacks, no opaque codes, no "Bad Request".
- The health badge counts request-level failures (5xx, timeouts, auth rejections), not results that carry `isError`. A server that answers 500 for bad input looks unhealthy; one that returns an error result does not. Return the result.
- When a recoverable failure inside an MCP App's view-registered tool needs the model to read it, the app-tool rules differ: Skill(authoring-kit:building-mcp-apps).

## Response shape

- Return the fields a decision needs, not the whole record. Natural-language names beat UUIDs where you can offer them; if ids are needed to chain calls, include both.
- A `response_format` argument (concise or detailed) is the cheap lever. Anthropic's Slack example used about a third of the tokens in concise mode (vendor-reported).
- Cap and paginate with defaults. State in the description how to page. When a result is truncated, the text says how to narrow ("use a more specific query"), so the model's next call is better and not just repeated.
- Claude Code writes a result over a documented size to a file and gives the model a path, and the hosted apps have their own ceiling; both are linked on the [build page](https://claude.com/docs/connectors/building/index.md) and Claude Code's MCP page. Shaping is the answer; raising the ceiling per tool is a last resort.
- Natural-language is fine for a summary a person reads. If code or a later tool must read it, return structure (see search-and-code).

## Structured output

- `outputSchema` is a contract: conforming `structuredContent` is mandatory once you declare it, and a text block carrying the same JSON should accompany it. Declaring one and returning only text breaks the contract.
- Whether Claude shows the schema to the model is not documented in the pages read for this skill, so describe the shape in the tool's description as well.

## Deployment checks that look like tool problems

- A tool that works in Inspector and fails in Claude is usually reachability or auth, not the tool: Skill(authoring-kit:building-mcp-servers).
- Do not branch on the client's reported name, and do not use it for authorisation; it is unauthenticated.
