---
description: 'Use when adding or debugging sign-in for a remote MCP server used by Claude: OAuth, API-key headers, lazy auth where some tools stay public, step-up scopes, or "Authorization with the MCP server failed". Claude gets this wrong from memory: it returns "please sign in" as a 200 isError result so Claude never starts OAuth, omits the resource_metadata pointer, matches loopback redirects with the port, parses /token as JSON only, and defaults to DCR. Load before writing, reviewing or advising on MCP auth.'
---

# Authentication for a Claude connector

Claude's OAuth client follows the MCP authorization specifications but is stricter in places. Everything here is a place where it differs or where models guess. The authority is Anthropic's [Authentication for connectors](https://claude.com/docs/connectors/building/authentication.md) and [Lazy authentication](https://claude.com/docs/connectors/building/lazy-authentication.md); numbers (latencies, cache window, the egress range, callback URLs) live there and are linked, not copied.

Decide authentication before writing tools. It changes what a tool handler is allowed to return.

## Pick the type

| Situation | Type |
|---|---|
| No per-user data | `none` |
| One organisation-wide key, no per-user identity | `static_headers` |
| Per-user data and your authorisation server can advertise Client ID Metadata Documents | `oauth_cimd` |
| Per-user data, no CIMD | `oauth_dcr` |
| Directory listing with heavy traffic and no CIMD | `oauth_anthropic_creds` (you hold a client Anthropic uses for token exchange) |
| Each customer must create their own OAuth client, or the URL varies per customer and neither CIMD nor DCR is available | `custom_connection` (email Anthropic first) |

Prefer CIMD or Anthropic-held credentials to DCR for anything expecting volume: DCR makes Claude register a new client on every fresh connection. The MCP 2026-07-28 revision deprecates DCR in favour of CIMD; Claude still supports both. A machine-to-machine `client_credentials` grant is not supported.

## The contract that starts sign-in

- **Return a real HTTP 401 with `WWW-Authenticate: Bearer resource_metadata="<url>"`, from the HTTP layer, before the MCP SDK sees the request.** A tool handler's return is always wrapped in a 200, and Claude ignores `WWW-Authenticate` on a 200. A 200 with `isError: true` and "please sign in" is plain tool text: no Connect card, no OAuth, ever. This is the most common mistake.
- **For lazy (mixed) auth, gate only `tools/call` of the protected tools.** Read the parsed JSON-RPC body (handle an array body). `initialize`, `tools/list` and public calls pass through unauthenticated. If `tools/list` returns 401 the user must sign in just to add the connector.
- **Name the minimum scopes in the challenge** (`scope="..."`). Without it Claude requests everything in `scopes_supported`, plus `offline_access` when the server lists it: an over-broad consent screen.
- **Step-up uses 403 with `error="insufficient_scope"`** and a `scope` listing every scope the user needs, old and new. Any other 403 is terminal. A 403 for "not signed in" is wrong; that is 401.
- **Never read a credential from the query string.** For `static_headers` read `authorization`, `x-api-key` or `x-auth-token`; another header name needs Anthropic's approval. A shared key identifies the organisation, never a user.

## Discovery

- `resource` in the protected-resource metadata must equal the exact URL users enter, path included. List your issuer first in `authorization_servers`: Claude uses only the first entry and does not fall back.
- Serve the metadata at both `/.well-known/oauth-protected-resource/<path>` and the root, and prefer an explicit `resource_metadata` URL in the 401 (it can sit on any HTTPS origin, which is the reliable route on platforms that only route a path prefix).
- Authorisation-server metadata may be RFC 8414 or OIDC discovery; one is enough, and hosted identity providers usually serve only OIDC. That host must be reachable from Anthropic's range too: a WAF on the identity provider breaks sign-in while the MCP server looks fine.
- **CIMD is chosen only when the metadata advertises both** `client_id_metadata_document_supported: true` and `"none"` in `token_endpoint_auth_methods_supported`. With the flag alone, Claude falls back to DCR.
- Advertise and accept S256 PKCE.
- Discovery documents are cached globally per URL for a few minutes; a change takes that long to land, and a failed refresh serves the stale copy.

## Redirects and the token endpoint

- Register `https://claude.ai/api/mcp/auth_callback` for the hosted apps. Claude Code uses a loopback redirect on an ephemeral port: match `http://localhost/...`, `http://127.0.0.1/...` and `[::1]` with the port ignored, `localhost` included although RFC 8252 discourages it. Matching the port, or only `127.0.0.1`, breaks Claude Code.
- `/token` must accept `application/x-www-form-urlencoded`; `/register` takes JSON. A JSON-only body parser returns 415 on the token endpoint and Claude does not retry another way.
- Return `invalid_grant` for a dead refresh token, not `invalid_request` or a custom code, and rotate refresh tokens for public clients, returning the new one in the response that invalidates the old.
- Answer discovery, registration and token requests inside the documented window and do not buffer behind upstream work.
- Validate tokens as a resource server: signature or introspection, `iss`, `aud` equal to your published `resource`, `exp`. Compare the RFC 8707 canonical form of `resource`, not the string the user typed. A host or scheme case difference or a trailing slash otherwise fails.
- On the consent screen, show the redirect URI's hostname, and for CIMD name the host of the `client_id` URL, not the self-asserted `client_name`.

## Per-customer URLs and enterprise

- A URL pattern needs an anchored expression with a lowercase host (Claude lowercases the input before matching). Prefer CIMD, then DCR, then `custom_connection`; Anthropic-held credentials cannot be used with a pattern, and pattern listings publish only once Verified.
- Auto-connect for an organisation (Enterprise Managed Auth) comes after baseline OAuth works, needs CIMD or an Anthropic-set client (not DCR), and has its own validation order and test list: [references/enterprise-managed-auth.md](references/enterprise-managed-auth.md).

## Check it from outside

`mcpprobe.py` runs the contract above against a URL and says why each check exists. `--lazy` needs `--protected-tool` and sends one unauthenticated call to that tool, so name one that fails harmlessly with empty arguments.

```
python3 "${CLAUDE_PLUGIN_ROOT}/skills/building-mcp-servers/scripts/mcpprobe.py" check https://your-server.example.com/mcp --only auth
python3 "${CLAUDE_PLUGIN_ROOT}/skills/building-mcp-servers/scripts/mcpprobe.py" check https://your-server.example.com/mcp --only auth --lazy --protected-tool get_my_orders
```

What a probe cannot see: your authorisation server's consent screen, the refresh path with a real token, and what Anthropic's side caches. Test those by adding the server as a custom connector (Skill(authoring-kit:building-mcp-servers)).
