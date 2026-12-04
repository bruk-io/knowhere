# Enterprise Managed Auth (auto-connect)

Read only when an organisation should connect its users to your connector with no consent screen. Claude presents your authorisation server with a signed identity assertion (a JWT based on the ID-JAG draft), your server validates it and returns an access token, and your MCP server sees an ordinary bearer token. The authority is Anthropic's [Enterprise Managed Auth for connectors](https://claude.com/docs/connectors/building/enterprise-managed-auth.md): it holds the exact claim list, the ten validation steps in their required order, the express admin setup requests and the pre-launch test cases. This page does not repeat them; it holds the decisions and the mistakes that cross-tenant leaks come from.

## Decide first

- **Only after baseline OAuth works.** The server must already meet the sign-in contract in Skill(authoring-kit:authenticating-mcp-servers). Auto-connect adds a grant; it replaces nothing.
- **Registration must be CIMD or an Anthropic-set client.** DCR is not supported here, and a client secret you entered in the portal is not used for these sign-ins.
- **Works with lazy auth, and not with authless servers.**
- **Only Verified listings are marked Auto-connect.** Plan for the Verified review, and for publishing setup documentation your customers' administrators can follow.
- **Two issuer kinds, one exchange.** An identity-provider-issued assertion (today Okta only) and a Claude-issued one differ in how you find the user, not in the token request.

## What to build, in judgement terms

- Advertise the JWT bearer grant and accept it at the token endpoint. Return `expires_in` and **no refresh token for this grant**: Claude exchanges a fresh assertion when the token expires, so a short lifetime is fine. Keep refresh tokens for the interactive flow.
- Use the JWT validation your authorisation server product or its vendor library provides. Do not write signature checks yourself.
- Return `invalid_target` for a failed resource check and `invalid_grant` for every other validation failure; return `access_denied` with a cause in `error_description` for a valid assertion from a user who is not a member of the workspace. Administrators see that text when they test the connection.
- Let customer administrators register trusted issuers in your product, and publish setup documentation that names the client id they must use.

## The mistakes that matter

- **Matching the issuer by host or prefix.** Claude issuer URLs differ only in their path, so a host or prefix match admits other customers' users. Match the whole URL, before fetching any keys.
- **Trusting `email` for a Claude-issued assertion that you have not verified.** An issuer URL is not a secret, and whoever runs an identity provider can put any address in `email`. Sign a user in by email only when your service has verified it, or the workspace has verified its domain with you. For an identity-provider assertion, find the user by `iss` plus `sub` together.
- **Accepting any `alg` the key set allows.** Accept ES256 and RS256 only; reject `none` and the HMAC family.
- **Skipping the `jti` replay check,** or accepting an assertion you cannot check. Remember each `jti` until `exp` plus your skew allowance.
- **Taking a key from the assertion's header,** or pinning one. Fetch the key set from the issuer's discovery document, and refetch on an unknown `kid`.
- **Changing your published `issuer` by a trailing slash.** The audience check is an exact match against it.
- **Treating `aud_tenant` as verified.** Claude does not check it; use it only to choose the workspace.
- **Forgetting that tokens outlive removal.** A user removed from the Claude organisation keeps any token already issued until it expires, so the lifetime bounds that exposure.

## Test it

Use the page's launch matrix as your negative tests (a path-only issuer variant, a replayed `jti`, a wrong `aud`, a removed issuer, an unverified address) and Anthropic's connection test in a test workspace. Anthropic asks for the launch details by email once every case passes.
