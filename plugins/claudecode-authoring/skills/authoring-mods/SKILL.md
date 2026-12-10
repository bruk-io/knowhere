---
description: 'Use when building a mod: a change to Claude Code''s own interface or behaviour as a TypeScript hooks module - a pane beside the chat, a band above the prompt, a status line, toast or theme, a slash command, or a hook that blocks or rewrites tool calls in code. Mods have traps Claude gets wrong from memory (hooks.json names a module; a guard without .catch fails open; every $.state key needs a types contract; elements come from $.ui.resolve; a page built where a pane was asked for), so load this before writing, reviewing, debugging or advising on any mod, even a small one.'
---

# Authoring Claude Code mods

A mod is a plugin whose `hooks/hooks.json` names a hooks module: one
TypeScript or JavaScript file exporting `register(on, options)`. Each hook is
`($, e, next)`: `$` is the engine, `e` the event's input, and `next(e)` runs
everything beneath and resolves to the event's result. It runs in-process on
every matching event, like a command hook, but it can draw, keep state and
rewrite what it is handed.

## First - is a mod actually the right extension type?

- **A command hook** (Skill(claudecode-authoring:authoring-hooks)) when a
  script on an event is enough: block a command, lint after an edit, inject
  context. It works from settings files, in any language, on any build.
  Prefer it.
- **A mod** when the behaviour has to draw (pane, band, row under a tool
  call, status line, toast, theme), keep state across events, rewrite an
  event's input in code, answer a slash command in code, or use the engine's
  nouns (`$.model`, `$.clock`, `$.tool`, `$.agent`).
- **A page or artifact** for a document someone reads or sends. When the
  person asks for a panel or for anything that stays beside the chat, build
  a pane, even if what it shows never changes.
- **A skill, rule or agent** when the model has to judge, not the engine
  react: Skill(claudecode-authoring:choosing-extension-types).

## The types are the reference

The engine writes this build's API as TypeScript declarations: every event's
input and result, every noun and method on `$` with an example, and every
element's props. Read them; never write the API from memory, because it moves
between builds. They are laid beside a mod, in
`.claude-plugin/types/claude-code/index.d.ts`, whenever the engine loads it
from a folder it hot-reloads (`claude --plugin-dir <folder>` in an interactive
session, `CLAUDE_CODE_PLUGIN_DIRS`, or `~/.claude/skills/<name>/`). The file
is long: search it for the name at hand (`'tool.call'`, `Pane: {`,
`ToolCallResult`) instead of reading it whole. Where the session also lists
Claude Code's own built-in mod skill (`plugin-authoring`), load it too: it sets up the session's
mods folder and points at the same declarations before anything has loaded.

## Choosing the shape

| The ask | What it is |
| --- | --- |
| a pane, panel, sidebar, live view | `$.ui.open({ id, title })` plus a `ui.render` hook on the `Pane` component with that `requestId` |
| a row above the prompt | a `ui.render` hook on `AbovePrompt`; `next(e)` when there is nothing to show |
| something under a tool call's row | a `ui.render` hook on `ToolUse` that keeps `await next(e)` in its tree |
| a status line entry, a toast | `$.ui.status(text)` (`undefined` clears it), `$.ui.toast(text)` |
| a theme | `$.theme.set(...)` at `session.start` |
| block or rewrite a tool call | `tool.call` with a `{ tool }` matcher: return `{ deny }`, or call `next` with a changed `e` |
| change a prompt or the system prompt | `prompt.submit`, `prompt.compose` |
| a slash command | `$.command.register` at `session.start`, answered by a `command.run` hook |

Look up each one in the types before writing it. A complete mod with a pane,
a guard, a command, a status line, a state contract and tests is in
[examples/touched/](examples/touched/).

## Judgement the validator cannot make for you

- **A guard must fail closed.** A hook that throws is skipped and the chain
  goes on, so a guard that crashes lets through what it was meant to stop.
  Give every hook that can refuse something a `.catch` that refuses where
  the hook had not yet called `next` (`next.called`) and replays `next(e)`
  where it had. Judge before calling `next`, so nothing runs twice. Validate
  lists each guard as `gating hook with .catch` or `without .catch`; which
  one it should be is your call.
- **Call `next` unless the hook answers for itself.** Returning without
  `next` hides the event from every plugin beneath and from the engine's own
  behaviour.
- **A reload keeps state, not variables.** Saving the module runs `register`
  and `session.start` again. Module variables start over, `$.state` stays for
  the session and `$.store` across sessions, so new code reads values the old
  code wrote. Declare every state value in the mod's types contract, and
  change the atom's `shape` tag when its stored shape changes, so the old
  value is declined rather than misread.
- **The module has no DOM and no Node.** Everything outside it goes through
  `$`, elements come from `$.ui.resolve(e)` for the surface drawing them, and
  files are imported by `import` declarations, never `import()`.
- **Surfaces differ.** The terminal, the desktop app, VS Code and mobile
  each draw a mod. `$.ui.open` resolves `{ isPlaced }`: say something useful
  where a surface draws no pane, and test on every surface.
- **Adding or withholding a noun on `$`** (`engine.create`) has exactly one
  spelling that validate accepts. Read it in the types before trying, and
  only when another mod has to call yours.

## Workflow

1. **Pick the event and the nouns** from the table above, then read their
   declarations in the types.
2. **Write the files**: `.claude-plugin/plugin.json`; `hooks/hooks.json`
   holding `modules` with one path relative to it; the module; and, if it
   keeps state, `types/index.d.ts` named as `types` in the manifest.
3. **Validate** with `claude plugin validate <mod folder>`. Read its notes as
   well as its errors: they list what the module hooks and calls, which hooks
   gate, and which state keys it reads and writes. `claude-lint` checks the
   `modules` key after every write too.
4. **Type-check** with `tsc -p <mod folder>` once the engine has laid the
   types. Before that, keep a `tsconfig.json` outside the mod folder, with
   the options given in the header of the declarations file, and include
   that file and the mod's folders.
5. **Test** with `claude plugin test <mod folder>`, which runs the mod's
   `*.test.ts` and `*.test.tsx` files against the engine. Hooks a test
   registers stand for the engine beneath the mod. Loop UI tests over every
   surface, and seed a value an earlier version stored.
6. **Run it** with `claude --plugin-dir <mod folder>`, plus `--debug` when
   a hook seems to do nothing: a skipped hook or a module that did not load
   gets a line saying why.
7. **Share it** like any plugin: list it in a marketplace's
   `.claude-plugin/marketplace.json` and install it with
   `/plugin install <mod> --marketplace <owner>/<repo>`.
