# From the message Claude shows to the cause

Claude's three connector errors each cover several causes on your side. Start from the message, check in this order, and run `mcpprobe.py check` against the URL first: it asserts most of the first-line causes from outside. Anthropic's page, [Troubleshoot your connector](https://claude.com/docs/connectors/building/troubleshooting.md), is the full walkthrough and carries the current ranges and limits.

## "Couldn't reach the MCP server"

Claude could not finish the connection handshake. It is not always a network failure.

1. **Your logs show nothing at all.** DNS: the hostname must resolve to a public IPv4 address, every address returned must be globally routable, and an AAAA-only host fails. Check from a machine outside your network (split-horizon DNS, dynamic DNS and VPN-only names are the usual causes).
2. **Your edge logs show 403 or 429 your application did not write.** A WAF, CDN or bot rule is blocking Anthropic's range.
3. **The URL answers 3xx to another host.** Register the final URL.
4. **The server answers but discovery is broken** (see the next block): this surfaces here too, and shows as the authorization server seeing no traffic.
5. **`initialize` times out.** Slow OAuth endpoints, an Origin check that rejects Anthropic's requests, or a firewall dropping its traffic.

## "Authorization with the MCP server failed"

The sign-in started and did not finish.

- **Cross-host redirect on the MCP URL** (the `Authorization` header is dropped on the way).
- **Issuer mismatch** between your authorization-server metadata and the issuer that signs tokens.
- **Audience mismatch.** Claude sends the RFC 8707 `resource` parameter as the canonical form of the MCP URL. The token's audience and your published `resource` must agree; compare the canonical form, not the string the user typed.
- **S256 PKCE not supported**, or not advertised.
- **Token endpoint too slow** or JSON-only (see Skill(authoring-kit:authenticating-mcp-servers)).
- **Microsoft Entra:** the MCP URL must be registered as an Application ID URI on the API app registration (error `AADSTS9010010`); the troubleshooting page has the version caveat.

If your server logs show the token issued and the connection still fails, report it with the `ofid_` reference from the error URL, the server URL and your timestamps, on the `anthropics/claude-ai-mcp` issue tracker. The id is time-limited.

## "Unexpected error while invoking tool"

The connector is connected and signed in; a call reached your server and your server returned an error result. There is no reference id. Run the same call in MCP Inspector, read your handler's log at that time, and check whether it fails for every user or one account.

## Sign-in redirects to /authorize on your own host

Claude could not read protected-resource metadata and fell back to treating your MCP origin as the authorization server. Add a `resource_metadata` pointer to the 401 challenge and make the well-known document answer 200.
