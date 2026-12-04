# Python server on `mcp` 2.x: the working shape

Read before writing the first line of server code. Python is the default language here and the SDK is `mcp` 2.x (`MCPServer`). This shape was run against `mcp` 2.3.0 and passed through `mcpprobe.py` and `appcheck.py`; check PyPI for the current version. Anthropic's two quickstarts are TypeScript on the v1 SDK, so for code shape this page and the SDK govern, and Anthropic's pages govern behaviour, limits and review rules.

## Minimal stateless server with an app tool

```python
from typing import Annotated

from mcp.server import MCPServer
from mcp.types import ToolAnnotations
from pydantic import Field

mcp = MCPServer("acme", instructions="One or two sentences on what this server is for and how its tools relate.")
VIEW = "ui://acme/chart.html"

@mcp.tool(
    title="Show chart",
    annotations=ToolAnnotations(title="Show chart", readOnlyHint=True),
    meta={"ui": {"resourceUri": VIEW}},
)
def show_chart(city: Annotated[str, Field(description="City name, e.g. Toronto")]) -> dict:
    """Chart recent temperatures for one city. Read-only."""
    ...

@mcp.resource(VIEW, mime_type="text/html;profile=mcp-app",
              meta={"ui": {"prefersBorder": False}})
def chart_view() -> str:
    return CHART_HTML  # one bundled file

app = mcp.streamable_http_app(stateless_http=True, json_response=True)  # ASGI; serve with uvicorn
```

Facts this encodes:

- **Stateless is a `streamable_http_app` argument**, not a constructor one, and `json_response=True` returns plain JSON instead of an event stream. Path defaults to `/mcp`.
- **`meta=` is how an app tool links to its view.** There is no Python `registerAppTool`: write the `ui.resourceUri` key yourself and give the resource the `text/html;profile=mcp-app` MIME type. `appcheck.py meta URL` verifies the link and the resource.
- **Title is two fields.** `title=` sets the top-level tool title and `ToolAnnotations(title=...)` the annotation one. Which the portal reads is unconfirmed, so set both (the probe warns on TL001).
- **Parameter descriptions need `Annotated`/`Field`.** The docstring becomes the tool description; without them arguments have no description and tool search and the model both suffer (TL012).
- **Icons** are passed with `icons=[...]` on `tool()` and reach `tools/list` on v2. Anthropic's design-guidelines page says the v1 TypeScript SDK drops them.
- **Resource view metadata** (`csp`, `domain`, `permissions`, `prefersBorder`) goes in the resource's `meta`. See [sandbox-and-domains](../../building-mcp-apps/references/sandbox-and-domains.md).
- **Errors:** raise from a tool and the SDK returns an `isError` result. A request-level failure (5xx) hurts the health badge; an error result does not ([distribution-and-plugins](distribution-and-plugins.md)).

## Host checks, and tunnels

DNS-rebinding protection is on by default: a request whose Host is not localhost gets `421 Invalid Host header`, so a tunnel or real domain fails until you allow it.

```python
from mcp.server.transport_security import TransportSecuritySettings

app = mcp.streamable_http_app(
    stateless_http=True, json_response=True,
    transport_security=TransportSecuritySettings(
        allowed_hosts=["acme.example.com", "acme.example.com:*"],
        allowed_origins=["https://claude.ai"],
    ),
)
```

Allow the exact hostname (the Host header may or may not carry a port), never disable the protection to make a test pass, and keep it on in production. Mounted inside a larger Starlette or FastAPI app, enter `mcp.session_manager.run()` in the parent's lifespan.

## Sign-in

Pass `token_verifier=` (an object with `async verify_token(token) -> AccessToken | None`) and `auth=AuthSettings(issuer_url=..., resource_server_url=..., required_scopes=[...])` to `MCPServer`. The SDK then serves the protected-resource metadata and answers unauthenticated requests with 401 and the `WWW-Authenticate` challenge Claude needs. Two points that are yours: set `AccessToken.resource` and turn on `validate_token_resource=True` so a token minted for another server is refused, and run the authorization server in a dedicated identity provider, not in the SDK's provider hooks. Contract and traps: [authenticating-mcp-servers](../../authenticating-mcp-servers/SKILL.md).

## Where Anthropic's pages and the SDK differ

| Topic | Anthropic's page says | Use |
|---|---|---|
| Server quickstarts (connector and MCP App) | TypeScript, `@modelcontextprotocol/sdk` 1.x, `ext-apps` 1.x | Python `mcp` 2.x here; for TypeScript, `@modelcontextprotocol/server` 2.x ([sdk-v2](sdk-v2.md)) |
| Files page | Names `mcp` 2.3.0 and `@modelcontextprotocol/server` 2.4.0 | Agrees with v2; the high-level `MCPServer` still flattens an upload request, so use the low-level server ([file-transfers](file-transfers.md)) |
| Tool icons | Notes v1 drops them | v2 sends them; verify in `tools/list` |
| Python class name in older examples and in training data | `FastMCP` (`mcp.server.fastmcp`) | `MCPServer` from `mcp.server` |
| Host validation | Local servers only | On by default in v2 and 421s through tunnels |

When a page and the installed SDK disagree on a method or field, trust the SDK's signature (`python -c "import inspect; ..."`) over the page, say so in the code review, and do not copy a version number from either.
