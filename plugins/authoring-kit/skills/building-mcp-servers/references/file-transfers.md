# File uploads and downloads (beta)

Read only when a tool must receive a user's file from Claude or return a file to it. The feature is a draft MCP extension (`io.modelcontextprotocol/files`) and Anthropic says to expect breaking changes, so the whole of this page is volatile: the authority is [Support file uploads and downloads](https://claude.com/docs/connectors/building/files.md) and the [extension spec](https://github.com/modelcontextprotocol/experimental-ext-file-uploads/blob/main/specification/draft/file-uploads.md). Copy no number from here.

This is not the same as saving a file from an MCP App view to the user's device: that is `app.downloadFile`, in Skill(authoring-kit:building-mcp-apps).

## Decide first

- **Is it needed?** Only for moving a user's file into or out of a tool, and only for a new tool. Adding a file argument to an existing tool can break clients that lack the extension.
- **Can you test it?** Not as a custom connector. Claude transfers files only for a connector added from your directory listing whose address exactly matches one on the listing, with every storage host approved by Anthropic first. A per-customer URL pattern gets no transfers. Plan the listing and host approval before the build.
- **Does your SDK support it?** The v1 TypeScript package supports neither direction, which is another reason to be on v2. Receiving uploads needs a library that can return the `upload_required` result type; the page names the tested versions. In Python, the high-level server classes in the tested versions turn that result into an ordinary one, so no file is sent: use the low-level server.

## Shape of the work

- **Upload** is two calls. The first returns `resultType: "upload_required"` with a target per file and an opaque `requestState`; Anthropic's servers send the bytes to your storage; the second call carries `requestState` and you verify before running the tool. Bind `requestState` to the tool, arguments and user; make it single-use when running twice is unsafe; never answer the second call with another upload request.
- **Download** returns targets in the result's `_meta` with the real size and type, a digest if you have one, and a URL that authorises itself.
- Prefer `credentials: "omit"` with short-lived signed URLs. `"include"` is only for same-origin URLs your own application serves, and is wrong for large or multiple uploads.
- Read what each call declares in `params._meta` and answer a call that cannot do the transfer with the documented error, not with a half-working result.

## Traps

- Editing the documented file-object `properties` or `required`, or putting `x-mcp-file` or a combinator on the root of `inputSchema`: calls then do not reach the tool.
- A framework body parser on the endpoint: a default size cap refuses large calls, and a parse failure can log `requestState`.
- Trusting the client-sent `mimeType` or `digest` without checking the bytes.
- Logging signed URLs, form fields or `requestState`.
- Caching: Claude can keep a tool list for hours, so add a test account before it connects and set the list's cache scope to private while staging a new tool.
