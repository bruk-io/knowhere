# The sandbox, content security and the sandbox domain

Read when the view loads outside assets, embeds a website, runs its own sign-in, or fails only on iOS or only in Claude. Authorities: Anthropic's [Embed a website](https://claude.com/docs/connectors/building/mcp-apps/embedded-sites.md), [Get started](https://claude.com/docs/connectors/building/mcp-apps/getting-started.md) (the domain rule) and [Troubleshoot MCP Apps](https://claude.com/docs/connectors/building/mcp-apps/troubleshooting.md), plus the extension's CSP section. Allowed hosts, forms, wildcard rules and refused hosts are on those pages and change.

## Content security

- The default policy blocks everything outside the page. Declare origins in the resource's metadata: fetch, XHR and sockets in `connectDomains`; scripts, styles, images, fonts and media in `resourceDomains`; nested frames in `frameDomains`. Every entry carries its scheme; keys are camelCase (the snake_case forms are OpenAI's).
- `resourceDomains` also widens script and style sources, so list only origins you trust. Bundling into one file avoids the question.
- **Embedded sites need two things:** the origin in `frameDomains` and Claude's approval (a Verified listing's allowlist, or the user's approval for a custom connector). A blocked origin shows no message: the view just has no site. Read the host's reported frame capability after connect and fall back to opening the site as a link.
- **On the embedded site, set `frame-ancestors`** to Claude's origin and the exact sandbox host for your connector. Never a wildcard on the sandbox suffix: it lets every other connector frame your site. Browsers check every ancestor, so omitting either fails.
- A view that embeds a site loses camera, microphone, geolocation and clipboard-write, and `requestFullscreen` fails, even when the metadata asks. The same is true of any view of a custom connector. `alert`, `prompt` and `print` do nothing, `confirm` returns false, and `window.open` and `target=_blank` do nothing.
- For sign-in inside an embedded site, mint a short-lived single-use token through an app-visibility tool and post it to the frame with the exact target origin. Claude passes no session, cookies need the cross-site attributes, and the browser's storage-access request is refused.

## The sandbox domain (`ui.domain`)

- Set it when the view runs its own OAuth, needs a CORS or API-key allowlist, or needs local storage or cookies in an embedded site. Without it the origin is per conversation and connector.
- The format is host-specific. For Claude it is the first 32 hex characters of the SHA-256 of the exact connector URL string, plus `.claudemcpcontent.com`. A trailing slash changes the hash; a mismatch shows an error instead of the app; a stdio server cannot use it. `appcheck.py domain` computes it. The OpenAI form is wrong for Claude, and hard-coding one host's value breaks the others.
- On anything the view calls directly (a CDN, a WAF, your API), allowlist `Origin: <hash>.claudemcpcontent.com`. **Do not gate on `Referer`:** iOS WebKit drops it on cross-origin subresource requests, which is the usual "works on desktop, fails on iPhone". Tool calls go through Claude's backend and are not affected.

## Test notes

- Desktop developer mode (Help, Troubleshooting) opens the web inspector; the app is the inner of two nested frames. Console lines tagged `[mcp-ext-apps-host]` report the host's `frameDomains` decisions. On iOS the view is a web view reachable from Safari's inspector on a Mac.
- Claude marks an open app from a custom connector Unverified; an embedded-site approval prompt carries the same warning. Neither is a defect.
- A connector added by URL long ago may need removing and re-adding after a listing change; a URL that matches a Community listing has its origins blocked.
