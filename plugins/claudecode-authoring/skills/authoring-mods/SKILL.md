---
description: 'Use when building a mod: a change to Claude Code''s own interface or behaviour written as a TypeScript hooks module - a pane or panel beside the chat, a band above the prompt, a toast or theme, a slash command answered in code, or a function hook that blocks tool calls from inside the engine. Mods have traps Claude gets wrong from memory (guards that fail open, state lost or misread after a reload, a hooks.json that names a module, a page built where a pane was asked for), so load this before writing, reviewing, debugging or advising on any mod, even a small one.'
---

# Authoring Claude Code mods

A mod is a plugin whose `hooks/hooks.json` names a hooks module: one
TypeScript or JavaScript file exporting `register(on, options)`. Each hook is
`($, e, next)`: `$` is the engine, `e` the event's input, and `next(e)` runs
everything beneath and resolves to the event's result.

What follows was checked on Claude Code 2.1.341. The engine's own type
declarations describe the build you run; where they disagree with this page,
they win on the API and this page holds the judgement.

**Before writing any code, load Claude Code's built-in `plugin-authoring`
skill with the Skill tool** wherever the session lists it, even though this
skill is already loaded. Loading it is what writes this build's declarations
and names where they are, and nothing else does that before a mod has loaded:
in evals, every run that skipped it found no declarations and guessed the
API. Take the mods folder and the declarations from it, and the judgement
from here.

## First - is a mod actually the right extension type?

What sets a mod apart: it **draws** (a pane, a band, a row under a tool call,
a toast, a theme), it **keeps state across events** in the session, or it
**uses the engine's nouns** (`$.model`, `$.clock`, `$.tool`, `$.agent`).
Without one of those, something simpler fits:

- **A command hook** (Skill(claudecode-authoring:authoring-hooks)) for a
  script on an event: block a command, rewrite a tool's input, lint after an
  edit, inject context. It works from settings files, in any language, on
  any build. Prefer it.
- **The `statusLine` setting** for a terminal status line a script can
  print. A mod's `$.ui.status` is for an entry that follows engine events or
  shows on other surfaces.
- **A skill or command** (Skill(claudecode-authoring:authoring-skills)) for a
  slash command whose answer is a prompt or a procedure. A mod's command is
  for one answered in code.
- **A page or artifact** for a document someone reads or sends. When the
  person asks for a panel or for anything that stays beside the chat, build
  a pane, even if what it shows never changes.

## The types are the reference

The engine writes the API as TypeScript declarations: every event's input and
result, every noun and method on `$` with an example, and every element's
props. Read them; never write the API from memory. Besides the copy
`plugin-authoring` names, they are laid beside a mod in
`.claude-plugin/types/claude-code/index.d.ts` once the engine loads it from a
folder it hot-reloads, such as one given to `claude --plugin-dir` in an
interactive session. The file is long: search it for the name at hand
(`'tool.call'`, `Pane: {`, `ToolCallResult`) instead of reading it whole.
Where you can find no declarations at all, say so and stop short of guessing:
a hook typed `any`, or one that probes `e` with optional chaining, is written
against a shape nobody checked.

## Choosing the shape

| The ask | What it is |
| --- | --- |
| a pane, panel, sidebar, live view | `$.ui.open({ id, title })` plus a `ui.render` hook on the `Pane` component with that `requestId` |
| a row above the prompt | a `ui.render` hook on `AbovePrompt`; `next(e)` when there is nothing to show |
| something under a tool call's row | a `ui.render` hook on `ToolUse` that keeps `await next(e)` in its tree, and in the terminal one on `ToolGroup` that unfolds it (below) |
| a status entry, a toast | `$.ui.status(text)` (`undefined` clears it), `$.ui.toast(text)` |
| a theme | `$.theme.set(...)` at `session.start` |
| block or rewrite a tool call | `tool.call` with a `{ tool }` matcher: return `{ deny }`, or call `next` with a changed `e` |
| change a prompt or the system prompt | `prompt.submit`, `prompt.compose` |
| a slash command | `$.command.register` at `session.start`, answered by a `command.run` hook |

Look each one up in the types before writing it. A complete mod with a pane,
a guard, a command, a status entry, a state contract and tests is in
[examples/touched/](examples/touched/).

## Judgement the validator cannot make for you

- **The terminal folds tool calls, and a folded call draws no card.** In its
  normal view a run of tool calls is one `ToolGroup` line ("Called
  appsdemo"), so the `ToolUse` row and any card hung on it show only in the
  ctrl+o transcript. Add a `ui.render` hook on `{ component: 'ToolGroup' }`
  that returns `next({ ...e, props: { ...e.props, isExpanded: true } })` when
  `e.props.calls` holds a call the mod draws for, and `next(e)` otherwise.
  Validate, `tsc` and `claude plugin test` all passed while such a card was
  invisible; only a real terminal session showed it.
- **A guard must fail closed.** A hook that throws is skipped and the chain
  goes on, so a guard that crashes lets through what it was meant to stop.
  Give every hook that can refuse something a `.catch` that refuses where the
  hook had not yet called `next` (`next.called`) and returns `next(e)` where
  it had: that replays the settled result and does not run the tool again.
  Validate lists each guard as `gating hook with .catch` or `without .catch`;
  which one it should be is your call.
- **Call `next` unless the hook answers for itself.** Returning without
  `next` hides the event from every plugin beneath and from the engine's own
  behaviour.
- **A reload keeps state, not variables.** Saving the module runs `register`
  and `session.start` again. Module variables start over, `$.state` stays for
  the session and `$.store` across sessions, so new code reads values the old
  code wrote. Change an atom's `shape` tag whenever its stored shape changes,
  so the old value is declined rather than misread. Validate refuses a state
  key the mod's types contract does not declare. A reload also ends the
  children the mod started with `$.process.open`, while `$.state` keeps the
  views they produced: a drawing with controls for a child must notice it is
  gone, for instance by keeping the child's token in a module variable and
  drawing "stopped" where a stored view has no live child.
- **Work that outlives a hook starts from a timer.** For a loop that runs on
  after the hook returns, such as one reading a child's output, start it with
  `$.clock.after(0, () => { ... })`; the `$` the hook captured stays usable
  there.
- **Code the mod did not write needs a real boundary.** Third-party code run
  through `$.process` (a web page's scripts in jsdom, which is no sandbox)
  gets the session's reach. Pass `sandbox: true` where the session has a
  sandbox, or use the runtime's own permission model, such as Node's
  `--permission` with `--allow-fs-read` naming only the helper's folder. In
  testing, a page's script escaped jsdom, read files and started processes
  until those flags were added.
- **Surfaces differ.** The terminal, the desktop app, VS Code and mobile
  each draw a mod, from elements `$.ui.resolve(e)` hands back for that
  surface. `$.ui.open` resolves `{ isPlaced }`: say something useful where a
  surface draws no pane, and test on every surface.
- **Adding or withholding a noun on `$`** (`engine.create`) has one spelling
  that validate accepts. Read it in the types, and do it only when another
  mod has to call yours.

## Workflow

1. **Pick the event and the nouns** from the table, then read their
   declarations in the types.
2. **Write the files**: `.claude-plugin/plugin.json`; `hooks/hooks.json`
   holding `modules` with one path relative to it; the module; and, if it
   keeps state, `types/index.d.ts`, named as `types` in the manifest.
3. **Validate** with `claude plugin validate <mod folder>`. It refuses what
   the engine would not load (a dynamic `import()`, an undeclared state key,
   a second module). Read its notes too: they list what the module hooks and
   calls, which hooks gate, and which state it reads and writes.
4. **Type-check** with `tsc -p <mod folder>` once the engine has laid the
   types; the declarations file's header carries a `tsconfig.json` for
   checking before that.
5. **Test** with `claude plugin test <mod folder>`, which runs the mod's
   `*.test.ts` and `*.test.tsx` files against the engine; hooks a test
   registers stand for the engine beneath the mod. Loop UI tests over every
   surface, and seed a value an earlier version stored.
6. **Run it** with `claude --plugin-dir <mod folder>` and look at what it
   draws there, which none of the checks above does. Add `--debug` when a
   hook seems to do nothing: a skipped hook or a module that did not load
   gets a line saying why.
7. **Share it** like any plugin: list it in a marketplace's
   `.claude-plugin/marketplace.json` and install it with
   `/plugin install <mod> --marketplace <owner>/<repo>`.
