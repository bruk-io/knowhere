# SDK v2: what Claude writes from v1 memory

Read before writing or reviewing server code. The baseline here is the v2 SDKs: TypeScript `@modelcontextprotocol/server` 2.x and Python `mcp` 2.x. Training data is mostly v1, so the first draft usually mixes the two. Check npm and PyPI for current versions; do not copy one from here. Authority: the [TypeScript v2 docs](https://ts.sdk.modelcontextprotocol.io/v2/) (the site root is v1) and its upgrade guide. For an existing v1 project, run the official codemod at the package root (`npx @modelcontextprotocol/codemod@latest v1-to-v2 .`), grep for `@mcp-codemod-error` markers, then use the traps below for what it cannot rewrite.

## TypeScript

- **The package is split.** `@modelcontextprotocol/sdk` is gone. Servers use `@modelcontextprotocol/server`; Node, Express, Hono and Fastify adapters are `@modelcontextprotocol/node|express|hono|fastify`. Import types and error classes from the package you already depend on. Never import `core-internal`.
- **Schemas are Standard Schema objects, and Zod must be v4.** Write `inputSchema: z.object({...})` with `import { z } from 'zod/v4'`. A zod 3 range installs and compiles, then `tools/list` fails at runtime while the process keeps running, so check the declared range, not the installed version. Raw `{ field: z.string() }` shapes are deprecated.
- **Register with `registerTool(name, { description, inputSchema }, handler)`.** The variadic `.tool()`, `.prompt()` and `.resource()` are removed. `registerResource` needs a metadata argument (`{}` if none). With no `inputSchema`, the handler's single argument is the context, not an args object.
- **The second handler parameter is `ctx`, not `extra`.** Signal is `ctx.mcpReq.signal`, request id `ctx.mcpReq.id`, session `ctx.sessionId`, auth `ctx.http?.authInfo` (undefined on stdio), the request `ctx.http?.req` (a web `Request`, so headers use `.get()`).
- **Entry point.** `createMcpHandler(() => createServer())` takes a web `Request` and returns a `Response`; `serveStdio` is the stdio equivalent. A handler that receives Node `IncomingMessage`/`ServerResponse` uses `toNodeHandler` from `@modelcontextprotocol/node`. `NodeStreamableHTTPServerTransport` and `WebStandardStreamableHTTPServerTransport` are the transport classes for session-keeping servers, and only those serve 2025-era clients. Stateless-by-default is `createMcpHandler`'s shape.
- **`createMcpHandler` checks no Host or Origin header.** Mount `hostHeaderValidation()`/`originValidation()` from `@modelcontextprotocol/express` (or the Hono, Fastify, Node equivalents; framework-agnostic helpers are in `/server`) in front of it. Through a tunnel, allow the tunnel hostname; keep the check on in production.
- **Bearer auth lives in `@modelcontextprotocol/express`** (`requireBearerAuth`, `mcpAuthMetadataRouter`, `OAuthTokenVerifier`); the runtime-neutral core (`requireBearerAuth` for fetch hosts, `verifyBearerToken`, `bearerAuthChallengeResponse`, `buildOAuthProtectedResourceMetadata`) is also exported from `/server`. Authorization-server helpers (`mcpAuthRouter`, `OAuthServerProvider`, proxy provider) exist only as a frozen v1 copy in `@modelcontextprotocol/server-legacy/auth`. Treat that as a bridge, and put the authorization server in a dedicated identity provider ([authenticating-mcp-servers](../../authenticating-mcp-servers/SKILL.md)).
- **Errors.** `McpError` is `ProtocolError`; `ErrorCode` is `ProtocolErrorCode`, with local-only codes in `SdkErrorCode`. Calling an unknown or disabled tool rejects with `-32602` instead of returning an `isError` result, so client code that checks `result.isError` for it needs a catch. `ProtocolError.message` no longer carries the `MCP error -32602:` prefix.
- **`outputSchema` is now typed against the handler's result.** A mismatched `structuredContent` fails to compile; a successful result may omit `content` and the server sends the JSON as text. Runtime validation is unchanged.
- **Content-Type.** POSTs whose media type is not `application/json` answer 415. A hand-rolled client or probe must send it.
- **Removed:** `SSEServerTransport` (a frozen copy is in `server-legacy/sse`), `WebSocketClientTransport`, the experimental tasks interception, `IsomorphicHeaders`. stdio transports moved to `@modelcontextprotocol/server/stdio`.
- **Serving 2026-07-28 is a separate step from upgrading.** Upgrading the packages alone leaves a `server.connect(new StdioServerTransport())` or hand-wired HTTP transport serving 2025-era clients only. Move the entry point to `createMcpHandler`/`serveStdio`. A server that keeps HTTP sessions routes 2025-era requests to its transport with `isLegacyRequest`, in front of `createMcpHandler(factory, { legacy: 'reject' })`.

## Python

- **`FastMCP` is `MCPServer`** (package `mcp` 2.x). Transport settings (host, port, path, stateless, JSON responses) move from the constructor to `run()` and `streamable_http_app()`.
- **Mounted in another ASGI app, the lifespan must enter `mcp.session_manager.run()`.** Skipping it fails on the first request, not at startup.
- **A Host header without a port gets 421.** Configure `TransportSecuritySettings` (allowed hosts and origins) for tunnels and real domains; keep it on in production.
- **File uploads:** the high-level server turns an `upload_required` result into an ordinary one in the tested versions; use the low-level server ([file-transfers.md](file-transfers.md)).

## MCP Apps on v2

`@modelcontextprotocol/ext-apps` 2.x takes the split server and client packages as peers and zod 4.2 or later. The view-side wire protocol is unchanged against 1.x, but never mix `@modelcontextprotocol/sdk` imports with the split packages in one project. See [building-mcp-apps](../../building-mcp-apps/SKILL.md).
