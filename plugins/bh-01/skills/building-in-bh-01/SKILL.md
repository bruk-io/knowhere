---
name: building-in-bh-01
description: "Bruk's bh-01 design system. Use when building or styling any UI in Bruk's own style (web page, artifact, Lit component, Textual TUI, Click CLI, dashboard) or when he mentions bh-01."
---

# bh-01

bh-01 is Bruk's personal design system: an instrument panel on warm paper. It uses warm neutrals, one mandarin signal colour, a pine secondary accent, LEDs, segment readouts and pixel matrices.

## Where it lives

- **The spec (source of truth):** a Design System artifact at https://claude.ai/artifact/1446fPKRbhFG9fiQZRFp8r. It holds platform-neutral tokens, foundations, 54 component specs and one mapping section per target. It holds no implementation code.
- **Web implementation:** https://github.com/bruk-io/bh-01, a Lit 3 library published as `@bruk-io/bh-01`. It conforms to the spec. Where the two disagree, the spec wins.
- **TUI (Textual) and CLI (Click) targets:** specified in the artifact, not built yet.

## How to use it

1. Read the spec from the artifact before designing anything. Use the Artifact tool's `read` action with a `path`:
   - `project/README.md` first: principles, content rules, visual foundations.
   - The target section for what you are building:
     - `project/targets/10-web-lit.md` for the web
     - `project/targets/11-tui-textual.md` for a Textual TUI
     - `project/targets/12-cli-click.md` for a Click CLI
   - `project/guidelines/01-media.md` for any terminal work. It has the rules for converting tokens to cells, the 16-colour fallback, the glyphs and the role markup.
   - `project/components/<Name>/README.md` for each component you use.
   - `project/tokens.json` for values. Generate CSS variables, Textual themes or Python constants from it. Never retype hex values by hand.
2. If the artifact cannot be read (no Artifact tool, or access fails), say so. Ask Bruk to paste the relevant section. Do not reconstruct values from memory.
3. Read the latest version every time. Bruk edits the system, so a copy from an earlier conversation may be stale.

## Rules that always apply

- Read only semantic tokens (`color-surface`, `color-primary`, `color-text-muted`), never the primitives (`color-mandarin`, `color-cod`). Support both the light and dark themes.
- Use one signal per view. Mandarin (`color-primary`) marks the single thing that matters.
- Status is always a word or glyph plus a colour. Success is sky (`color-success`). Pine is the secondary accent and links (`color-accent-secondary`, `color-link`) and is never used for status.
- Use no emoji. Uppercase is only for instrument labels. Commands are verb + object in Title Case. Keys are written like `Ctrl+N`.
- Some light-theme pairs fail WCAG AA as shipped (see `project/guidelines/03-accessibility.md`). Do not silently re-tint. Point out the relevant proposed fix instead.
- In prose, use Canadian/British spelling and plain hyphens, never em dashes.

## Per-target quick reference

- **Web or one-off HTML:** tokens become `--bh-<name>` custom properties, with themes on `[data-theme='light'|'dark']`. Use `@bruk-io/bh-01` components (`<bh-button>` and so on) in real web apps. A standalone artifact page may instead generate CSS variables from `tokens.json`.
- **Textual:**
  - Generate the `bh-01-light` and `bh-01-dark` `Theme`s, with the semantic colours in `variables` as `bh-<name>` and used in TCSS as `$bh-<name>`.
  - Register the themes and set `App.theme` in `App.__init__`, not in `on_mount`.
  - Return defaults from `get_theme_variable_defaults()`.
  - Controls are one row tall. Spacing converts at 8px per cell across and 16px per row down.
- **Click:**
  - Style by role with `click.style(fg=(r, g, b))`.
  - Honour `NO_COLOR` yourself (Click does not) and use colour only on a TTY.
  - Data goes to stdout. Status, progress and errors go to stderr, prefixed `Error:` or `Warning:`.

## Changing the system

Change the spec first, then the implementations. To revise the artifact, follow its Design System type instructions:

1. Read each file you will change.
2. Publish only those files.
3. Send the index last, with `lastChange` set.

Never let an implementation drift from the spec on its own.