---
description: 'Use when designing, reviewing or restyling the UI of an MCP App (a ui:// view inside a Claude conversation): what to build, display mode, mobile layout, transparent background, host style variables, loading and error states. Without it Claude invents CSS variable names (--color-bg, --border-radius-small), paints an opaque body, builds dropdowns and inline scroll areas, treats "fullscreen" as "big", and forgets safe-area insets. Load before designing, reviewing or advising on the look of an MCP App.'
---

# Designing an MCP App for Claude

An MCP App is an interface rendered inside the conversation, not a web page that happens to be in a frame. Anthropic's rule of thumb is that it should feel native to Claude: it borrows Claude's colours, type and radii from the host, sits on the chat surface instead of covering it, and does one thing the user can finish without leaving.

The authority is Anthropic's [Design guidelines](https://claude.com/docs/connectors/building/mcp-apps/design-guidelines.md), [Display modes](https://claude.com/docs/connectors/building/mcp-apps/display-modes.md) and [Blend your MCP App with Claude's theme](https://claude.com/docs/connectors/building/mcp-apps/transparent-theming.md). The full token table (names with their hex values), the numeric thresholds and the side-panel dimensions are there and move; this skill holds the judgement and the traps. Wiring (tools, metadata, the SDK): Skill(authoring-kit:building-mcp-apps).

## Decide whether to build one

- Build a view for a task the user can finish in the conversation: confirm a prepared action, choose among comparable items, adjust a result, see a chart. Otherwise return text.
- Anthropic lists the anti-patterns: long-form or static content, multi-step workflows, deep navigation (drill-ins, breadcrumbs, several views), and a text box that duplicates the composer.
- Put **direct manipulation of content you already hold** in the app (toggles, sliders, filter and sort, expand and collapse, confirm). Put **anything that needs language understanding** in chat (typed input, follow-ups, refine, redo, navigation). Neither side should imitate the other.
- Always return a text result with the tool, so a host or surface with no UI still works (Claude Code never renders the view).

## Pick the display mode by content

- **Inline is the default** and the only mode every user has. A card for status, confirmation or a summary: few actions at the bottom, a handful of data points, no drill-ins, no menus. A carousel for a small set of comparable items with identical card dimensions.
- **Side panel and fullscreen are for workspaces:** dashboards, editors, maps, boards, documents the user and Claude work on together. Claude reports `displayMode: "fullscreen"` for both, and the side panel can be narrow, so lay out by `containerDimensions` and not by the mode name.
- Never nest a vertical scroller inline. The conversation owns vertical pan on touch and the host clips inline height. Fit the content and report the height; if you need a scrollable viewport, request fullscreen.
- Replace dropdowns, context menus and popovers with segmented buttons, toggle chips or inline tabs: the container clips them and they collide with host UI. No floating panels in fullscreen either, because the composer overlays.
- Re-run layout on every host-context change (mode, size, theme and safe area all change during a view's life). The mechanics and the request rules are in [references/display-modes.md](references/display-modes.md).

## Make it native

- **Transparent chrome.** `html` and `body` get no background, the page declares `color-scheme: light dark`, and the card's border comes from `prefersBorder: false` in the metadata. An opaque body hides the chat surface and breaks dark mode. Put a `--color-background-*` token on an inner container only.
- **Host tokens for structure, brand colour for accent.** Backgrounds, text, borders and rings come from the host's variables; never hard-code them, and test light and dark. Wiring and the fonts trap: [references/theming.md](references/theming.md).
- **Type:** three sizes (heading, body, caption), two weights. **Radii and borders** from tokens only. **Icons** monochrome outline, never the only carrier of meaning.
- **Mobile first.** Design from a narrow width up, full width, no fixed widths, generous tap targets with spacing, primary actions low in the card, a peek of the next card in a carousel. Apply the safe-area insets as padding or the mobile nav bar and composer bury your buttons.
- **States.** A skeleton that matches the final layout, not a spinner, and give it real height: a root with no intrinsic content reports zero height and the app is invisible. Anthropic's pages have no empty-state or error-state rules; the practice (from the MCP Apps SDK patterns, not Anthropic policy) is to show the failure in the view and tell the model through the tool result or a context update.
- **Accessibility:** contrast at the AA level, keyboard navigation, text alternatives, a visible focus ring, tested with assistive technology.
- **Assume it restarts.** A view can stop running behind a card and reload from its HTML. Keep anything that matters on your server; use local storage only for cosmetic state, keyed by an id the server issues.

## What Claude gets wrong from memory

- Invented or ChatGPT-era variable names. The real families are `--color-{background|text|border|ring}-*`, `--font-*`, `--border-radius-*`, `--border-width-regular` and `--shadow-*`; the spec's own example contains `--border-radius-small`, which is not one of them. In CSS it is `var(--color-background-primary)`; the docs' table drops the leading dashes.
- `background: #fff` on the body, `100vh` roots, `prefers-color-scheme` instead of the host theme, light-only palettes.
- Calling the style helpers but not loading the font: the Anthropic Sans face needs the font host in the resource's `resourceDomains` metadata, or `--font-sans` names a font that never loads and you silently get a generic sans.
- Branching on `displayMode === "fullscreen"` to mean large.
- Calling `requestDisplayMode` on load or a timer (refused), or treating a resolved promise as success (a refusal resolves with the current mode).
- Listing a made-up mode such as "sidebar" in `availableDisplayModes` (the connection fails).
- Camera, microphone or location: Android has none; iOS only after the permission metadata and user consent; and mobile does not report them in host capabilities, so call the API and handle refusal rather than gating on that field.

## Check it

`appcheck.py html` lints a view's HTML offline for the mechanical part of the above (variable names, opaque body, colour literals, connect order, sandbox-hostile calls, display-mode values) and states each check's reason and limit. It cannot see layout or contrast; render at a narrow width, a mid width and a wide width in light and dark, and look.

```
python3 "${CLAUDE_PLUGIN_ROOT}/skills/building-mcp-apps/scripts/appcheck.py" html path/to/view.html
python3 "${CLAUDE_PLUGIN_ROOT}/skills/building-mcp-apps/scripts/appcheck.py" rules
```
