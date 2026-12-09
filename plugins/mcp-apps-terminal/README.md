# mcp-apps-terminal

A proof of concept: shows MCP Apps in Claude Code's terminal. When Claude calls a
tool that has an MCP App, the mod runs the app's HTML page in a headless DOM and
draws it as a card under the tool call, using the terminal's own elements. Buttons
in the card click the real page, so its own code runs, and calls the page makes
to its server go through Claude Code's MCP connection.

## How it works

1. A `tool.call` hook notices a call to a tool listed in `APPS` in
   `hooks/register.tsx`, and reads that tool's `ui://` page with Claude Code's
   built-in `ReadMcpResourceTool`.
2. It starts `helper/helper.mjs` with Node. The helper loads the page in jsdom
   and plays the MCP Apps host: it answers `ui/initialize`, sends the tool's
   input and result, and passes `tools/call` and `ui/open-link` back to the mod.
3. The helper reports a plain tree of the live page (`TreeNode` in
   `types/index.d.ts`). The mod keeps it in `$.state` and draws it as a card on
   the `ToolUse` row.
4. A press on the card is sent to the helper, which clicks the element in the
   page.

## Install

At the prompt of a terminal session:

```
/plugin install mcp-apps-terminal --marketplace bruk-io/knowhere
```

From a shell:

```sh
claude plugin install mcp-apps-terminal --marketplace bruk-io/knowhere
```

It needs Node 22 or newer on your `PATH`.

## Try it

The plugin carries a demo MCP server with one app, a counter. From a clone of
knowhere:

```sh
claude mcp add appsdemo -- node <knowhere clone>/plugins/mcp-apps-terminal/demo/server.mjs
```

Then ask Claude to "call the appsdemo counter tool with start 3". The card shows
under the call; click its buttons.

## Limits

- **Which tools have an app is written by hand.** MCP Apps names a tool's page
  in the tool's `_meta.ui.resourceUri`, which Claude Code doesn't pass to mods.
  Add a row to `APPS` for each tool.
- **The page's scripts are untrusted code.** jsdom is no sandbox, so the helper
  runs under Node's permission model: it may read only its own folder, and may
  not start processes. Without those flags, a page's script can read your
  files.
- **A terminal shows less than a browser.** Styling, canvas and SVG are lost;
  text, buttons, links, inputs, headings, `pre` blocks and flex rows are kept.
- **Not every host request is supported.** `ui/message`, `ui/update-model-context`
  and resource reads from the page are refused.
- **Typing into a card's input did not work in testing.** A click on the input
  in a transcript card didn't give it the keyboard.
- **A reload of the mod ends its apps.** The card says so; call the tool again.

## Building

`helper/helper.mjs` and `demo/counter.html` are built from `build/src`:

```sh
cd build && npm install && ./build.sh
```

The build needs `bun`. `build.sh` fails if the bundle still names the build
folder, since a baked-in path would break the helper on any other machine.
