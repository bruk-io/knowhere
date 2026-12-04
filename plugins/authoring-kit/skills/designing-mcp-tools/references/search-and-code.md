# Tool search, programmatic calling and input examples

What Anthropic's advanced tool-use features ask of an MCP server author. All three are documented for the Messages API, and the feature status, model lists, beta headers and limits change often: the authorities are [Tool search tool](https://platform.claude.com/docs/en/agents-and-tools/tool-use/tool-search-tool), [Programmatic tool calling](https://platform.claude.com/docs/en/agents-and-tools/tool-use/programmatic-tool-calling), [Define tools](https://platform.claude.com/docs/en/agents-and-tools/tool-use/define-tools) (it holds `input_examples`), [Manage tool context](https://platform.claude.com/docs/en/agents-and-tools/tool-use/manage-tool-context), the [MCP connector](https://platform.claude.com/docs/en/agents-and-tools/mcp-connector) and, for Claude Code, [its MCP page](https://code.claude.com/docs/en/mcp). Nothing here repeats a version string, a header or a percentage. Checked against those pages on 2026-12-04.

## Which feature, when

Pick by where the tokens go (Anthropic's Manage tool context page): tool search when definitions are the bloat (many tools, most unused per turn), programmatic calling when the bloat is a chain of tool results that one script could consume, prompt caching when stable definitions repeat, context editing when old results go stale. A server author controls only the inputs: keep `tools/list` stable (reordering or rewording per request defeats caching, and a client can pin a server's tool list), emit `list_changed` only for real changes, and keep results lean.

## Tool search

- Claude loads only a few relevant tools from a deferred set and searches names, descriptions, argument names and argument descriptions. So your text is an index: name by service and resource, put the words a user would say first, describe every parameter.
- With the connector API, deferral is set on the toolset (default config for a server, or per tool), never on a tool you define. In Claude Code, tool search is on by default for MCP tools: only names and server `instructions` load at session start. Write `instructions` the way you would write a skill description: the task categories, when to look for your tools, what they can do.
- A server author's knob in Claude Code is a `_meta` hint to keep a tool always loaded; the user's own setting can override it, and every always-loaded tool costs context, so use it for the one to five tools nearly every turn needs.
- Descriptions are truncated at a documented length (longer for tools loaded through search). Text past it is never seen and never matched.
- Prefer fewer consolidated tools. Anthropic reports selection accuracy degrading once a model sees dozens of tools and tool search paying off from about ten.
- Do not build your own search tool into the server or pad descriptions with keywords: nothing recommends it.
- Surfaces: the Messages API, the MCP connector and Claude Code are documented. What claude.ai, Desktop and Cowork do with a large tool list is not documented in the pages read; assume nothing.

## Programmatic tool calling

- Claude writes code in a sandbox that calls your tools as functions, in loops and in parallel, and only the final output enters its context. Each call returns **a string**: the text of the tool result. The code parses it, so a server that returns prose gets prose.
- So for read tools meant to be scripted: return one JSON document in a text block with a stable shape; use the same field names and nesting across list, get and search tools; paginate with an opaque cursor and filters and say how to loop; make errors parseable; mark safe-to-repeat tools `idempotentHint: true` and reads `readOnlyHint: true`; keep each call quick (a pending call times out after minutes).
- **Document the return shape in the description** (field names, types, enums, units, null rules). The code is written before the tool is called, from descriptions. Whether the output schema reaches the model or the code is not documented, so say it in prose too, and keep both identical.
- Avoid self-referential (`$ref`-recursive) input schemas: they break the caller setting.
- **Do not promise the feature to your users.** Anthropic's page lists tools provided by an MCP connector as not callable programmatically. The shape discipline still pays off for client applications that wrap MCP tools as ordinary client tools, and for surfaces that may add support; whether any Claude surface offers code-over-MCP is a gap.
- `allowed_callers` is a hint, not a security boundary: still validate on the server.

## Tool use examples

- The API's `input_examples` is a property of a tool definition sent to the Messages API. MCP's tool type has no examples field and no `_meta` convention for one. Put one to three realistic calls in the description, or in one parameter's description for a single odd format.
- Spend them on what a schema cannot say: id and date conventions, which optional fields go together, nested shapes. Skip them for simple tools; Anthropic's guidance is a few examples with realistic values, varying minimal to full (vendor-reported accuracy gains on complex parameters).
- Examples in prose cost description length, and the front-loading rule applies. Validate any example in a description against your own input schema in your own tests.

## Stale information models repeat

- The 2025 blog's beta header for these features is no longer how they are enabled; tool search and programmatic calling are documented as stable with versioned tool types, while the MCP connector remains beta with its own header. Link, do not copy: these strings change.
- Description caps were smaller in older Claude Code releases.
- Haiku-class models and older Opus models are excluded from some features: the model list is on each page's front matter.
