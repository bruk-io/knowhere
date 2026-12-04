# Theming an MCP App in Claude

The recipe behind "make it native". The token names, values and the current list are in Anthropic's [style variables table](https://claude.com/docs/connectors/building/mcp-apps/design-guidelines.md) and the page [Blend your MCP App with Claude's theme](https://claude.com/docs/connectors/building/mcp-apps/transparent-theming.md); the SDK exports the helpers named below from `@modelcontextprotocol/ext-apps` (check the package for the current names before relying on this page).

## The four parts

1. **Transparent document.** `html, body { margin: 0; background: transparent }` and `<meta name="color-scheme" content="light dark">`. Keep the meta tag even though the theme helper sets the colour scheme at run time: it governs first paint, and a mismatched value gives the frame an opaque white or near-black backdrop. Set `prefersBorder: false` on the resource so the host draws no frame; if it is unset the default differs (borderless on the web, bordered on mobile), so set it explicitly.
2. **Apply the host's styles on connect and on every host-context change:** the theme (so `light-dark()` resolves), the style variables (so `var(--color-...)` has values) and the fonts (so `--font-sans` names a loaded face). In React the SDK offers a hook that does all three.
3. **Fonts need a content-security entry.** Anthropic Sans loads from Claude's asset host, which must be listed in the resource's `resourceDomains`. That list also feeds script and style sources, so list only origins you trust and bundle any other font into the page.
4. **Fallbacks on every variable.** `var(--font-sans, system-ui, sans-serif)`, `var(--color-text-primary, light-dark(#141413, #faf9f5))`. Hosts may send some, all or none of the variables, and a partial colour set clashes.

## Token families, not values

`--color-background-*`, `--color-text-*`, `--color-border-*` and `--color-ring-*` each take roles such as primary, secondary, tertiary, inverse, ghost, info, danger, success, warning and disabled (ring has fewer). `--font-sans`, `--font-mono`, `--font-weight-*`, `--font-text-*-size` and `--font-text-*-line-height`, `--font-heading-*-size` and its line-height, `--border-radius-*` from extra-small to full, `--border-width-regular`, `--shadow-*`. Use danger, success and warning roles for state, not decorative colour. There is no spacing scale in the host tokens.

## Where it goes wrong

- The corpus example that sets `background: var(--color-background-primary)` is for an inner container; the document itself stays transparent.
- Theming with `prefers-color-scheme` follows the operating system, not the Claude setting.
- A hard-coded palette, or one that ignores the host theme, is the usual reason an app looks fine in a test page and wrong in a conversation.
- Check a custom brand colour for contrast against both the light and dark surfaces, since you do not control the surface.
