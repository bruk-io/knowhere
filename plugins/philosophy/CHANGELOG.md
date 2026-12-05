# Changelog

## 0.8.0

Philosophy is now principles only, and names no other plugin.

- **Breaking: the work loop is gone.** The step skills (`capture-intent`, `size-work`, `accept-work`, `write-spec`, `write-plan`, `record-decision`, `plan-change`, `delegate-work`, `verify-work`, `close-work`, `learn-from-work`), the `reviewer` agent, the board rule, the board scripts (`board-check`, `close-task`, `record-check`, `tick-intent`, `migrate-layout`) and `docs/board-examples.md` are removed. Work planning belongs to the asdlc plugin. `constraints.md` keeps the principles behind the loop (keep the plan visible, closing is a separate decision, size by complexity) without naming a skill, board or script.
- **Breaking: the Python rules and `python-idioms` moved** to the new python-idioms plugin, where the skill is `python-idioms:choosing-python-idioms`. Install it alongside for the same Python behaviour.
- **The writing conventions moved** to the bruk-style plugin: Canadian spelling, hyphens instead of em dashes, technical writing without hedging, and what a review comment says.
- **The C4 convention moved** to the system-modelling plugin, where diagrams are written.
- The guard keeps only the `main` check on `git init`. Its board and reviewer checks went with the loop.
- `hooks/context.py` names itself from `plugin.json`, so python-idioms carries an identical copy.

## 0.7.0

- **A piece of work keeps its intent, spec and plan as named files, grouped by type.**
  `backlog/intents/<name>.md`, `backlog/specs/<name>.md` and `backlog/plans/<name>.md`
  share `<name>` (for example `nux-ep2`), and the shared name is what pairs them: no
  `Intent:` line in a spec and no `documentation:` key on anything. Tasks, drafts,
  decisions and completed items stay where Backlog.md puts them. Backlog.md does not
  manage the three new folders, so the files have no ids and no CLI, and it never
  rewrites them.
- **An intent is a file, not a task.** Its frontmatter holds `title`, `status`
  (`Draft`, `To Do`, `In Progress`, `Done`), `assignee` and the `size-n` label. Every
  task in the work carries the work's name as a label (and a `references` link to the
  intent), which Backlog.md keeps through edits, and a task created under one with `-p`
  is in the work through its parent. `board-check`, `route` and `close-task` take the
  name where they took an id, and an intent still routes to the orchestrator and stays
  open while any task in the work is. `board-check spec <name>` also works.
- **The plan sequences the work, and the tasks are derived from it.** `plans/<name>.md`
  has a `## Slices` list in the order the slices land, each saying `Tester sees:` what
  a tester can observe and optionally `Depends on:` an earlier slice. New checks: the
  plan exists before the intent is split, the slices are numbered in order and each names
  what a tester sees, every task in the work carries a `slice-n` label for a slice the
  plan has, and every slice has a task. A leaf's own `## Implementation Plan` is
  unchanged. The new `write-plan` skill writes the plan and derives the tasks.
- **New pairing checks.** A spec or plan with no intent of the same name is reported,
  and so is an intent with an unusable name (the name is a label, so it cannot look like
  an id or a `size-` or `slice-` label) or status.
- **The approvals before a split are checks, not just prose.** `board-check` reports an
  intent that has accepted tasks while still a `Draft`, a `size-8` intent with tasks and no
  spec, and a spec with no `Spec approved by @name` under the intent's `## Notes`. Each
  message says why: accepting is the decision to split, large work gets its requirements
  first, and product approves the whole before the work is cut up.
- **Skills and rule describe the new layout.** `capture-intent` writes the intent file,
  `write-spec` writes `specs/<name>.md` with no doc type, `Intent:` line or `--doc`
  link, and `size-work`, `accept-work`, `plan-change`, `close-work` and `record-decision`
  read the intent from its file. `rules/board.md` describes the layout. `docs/board-examples.md`
  is rewritten around one piece of work in the new layout.
- **`tick-intent` and the guard.** A reviewer has no Edit tool and an intent has no CLI,
  so `scripts/tick-intent <name> <n>...` ticks `## Done when` boxes and changes nothing
  else. The guard that holds `Done` to `close-task` now covers intent files.
- **Migrating.** `scripts/migrate-layout <board-root> --name <name> [--dry-run]` moves an
  intent task's content to `intents/<name>.md` and removes the task, moves its spec doc
  to `specs/<name>.md` and the plan doc under `docs/plans/` to `plans/<name>.md`, and
  labels each child task with the name, removing its `parent_task_id` (which would point at
  a task that no longer exists). It prints what it cannot do as `by hand:`: the `slice-n`
  label on each task, and a plan with no numbered `## Slices`, which `board-check` reports
  until fixed. The old layout still checks, so a board can move one piece of work at a
  time. Moving resets what "accepted" means for the intent's finish line to the commit
  that adds the intent file, so commit the migration, then change nothing in `## Done when`
  without `finish-moved`.

## 0.6.0

- **The Backlog.md board version is back, and the self-running intent loop is gone.**
  0.5.0 replaced the board with an intent, spec, build and review loop that ran as
  GitHub workflows. It was too slow to be worth it, so this release restores 0.4.6's
  plugin as it was: the work-loop skills from `capture-intent` to `learn-from-work`,
  the `reviewer` agent, `board-check`, `close-task` and `record-check`. The intent,
  spec, build, review and respond commands, their scripts, hooks, evals and workflow
  templates are removed. The version is 0.6.0, not 0.4.7, so installs of 0.5.0
  update to it.

## 0.4.6

- **Published in the knowhere marketplace** (`bruk-io/knowhere`, `plugins/philosophy/`),
  which is now its source. Install with `philosophy@knowhere`.
- **The test rule is split by layer.** `rules/python-tests.md` keeps how to choose a
  layer and the order of work, for any test file. `python-tests-unit.md`,
  `python-tests-integration.md` and `python-tests-e2e.md` each carry one layer's
  constraints and arrive only when a file in that layer's directory is touched.
- **Three test layers, defined by where the mocks start.** `rules/python-tests.md` had
  four layers (unit, functional, adapter, e2e) and retired "integration test", while the
  philosophy document makes integration tests the default for new behaviour. The rule now
  agrees with the document: a unit test tests one function, which is pure, so nothing is
  mocked; an integration test runs the program's own parts together, with the world faked
  at its edge and nowhere else; an e2e test runs against the real world with nothing
  faked, the whole program or one gateway against the real thing it wraps. "Functional
  test" and "adapter test" are retired, and the README's planned item about the
  disagreement is gone.
- **The reviewer's preloaded skill is an indented list item again,** the form
  `test_agent_preloads_resolve` reads; the upload had flattened it and the test failed.

## 0.4.5

- **The Python rule carries the examples from the idioms document.** The pure core, thin shell retry loop
  with its one-line tests, the `match` ending in `assert_never`, and the short examples
  for `sentinel`, `copy.replace`, generics, flattening and the bare-name capture were
  only in the `python-idioms` reference, which loads when the skill triggers and the
  reference is read. The rule arrives the first time a Python file is touched, so the
  examples now reach every owner-mode Python session. "Shape of the code" is split into
  "Core and shell" and "Classes and names" so the example sits beside the bullets it
  shows. The reference is unchanged.

## 0.4.4

- **Restored the workflow lines 0.4.3 cut from `learn-from-work` and `delegate-work`.**
  They mention hooks and subagents, but they are steps of the work loop, most of them
  from the bh-02 usage feedback: where each lesson goes, that a worker's brief carries
  the task and not its process, the delegation depth budget, and when a recurring
  hand-off earns a subagent definition. The line between the plugins: philosophy says
  where a lesson goes and how work is handed off; authoring-kit says how to build the
  skill, rule, or hook well. `rules/agent-tooling.md` was only the second kind, so its
  removal stands.

## 0.4.3

How to author Claude Code extensions belongs to the `authoring-kit` plugin, so it is
gone from here.

### Removed

- **`rules/agent-tooling.md`.** It matched the same files as authoring-kit's rules and
  restated its standard, so one touch delivered both. Four of its lines are not in
  authoring-kit yet and move there if they still matter: add a skill or rule only after
  the model has demonstrably got something wrong; adjust model and effort from evals;
  get evals working for one skill before an eval library; a workflow document states
  principles and is not a checklist.
- **The `<plugin>/` path alias** in the context hook, which only `agent-tooling` used.
- **From `delegate-work`:** setting the subagent spawn depth, when a job deserves a
  subagent definition, and what belongs in a worker's brief versus a hook.

### Changed

- **`learn-from-work`** sends a lesson about how Claude works to
  `authoring-kit:choosing-extension-types` instead of choosing the kind itself.
- **"Never weaken a check to make it pass"** moved from `verify-work` to the
  constraints. It must hold whether or not the skill loads.
- **`python-idioms`** no longer triggers on "writing Python": the Python rule already
  arrives when a Python file is touched and names the skill, so the description keeps
  only what a person asks for.

## 0.4.2

From the second authoring-kit review.

### Added

- **`scripts/record-check`** runs a check and appends the command, its exit code and its
  own output to the task, so the evidence is never retyped. `--tier fast` and
  `--tier full` run the commands the repository declares in `.claude/checks.json`;
  `verify-work` and the reviewer use them. With `--repro` it records a failing test and
  its commit, and `close-task` refuses if that test changed since. A bug closes with a
  repro, or a note starting `No repro:`. Declared checks run from the board's own
  repository, and `close-task` refuses a task whose `.claude/checks.json` changed since
  it was accepted, unless a note starting `Checks changed:` says why.
- **`board-check parallel`** reports tasks that share files or wait on each other, which
  `delegate-work` used to ask the model to judge.
- **`board-check route`** gives the model and effort for a task from its type and size,
  and `route --sweep` the model for a sweep. The table is in `scripts/board.py` and
  names model aliases, not versions, so no skill names a model.
- **The guard** allows the reviewer's own calls without a prompt, so the close runs
  with no person in the loop, on purpose. The allow is read strictly and fails closed:
  a `$`, a backtick, a `#`, a redirect, an assignment, a wrapper or a script named by a
  relative path means the usual prompt. The guard also reads the command inside
  `record-check`, and denies `git init` without `main` unless git defaults to it.
- **The context hook** gives a file inside a plugin a `<plugin>/` alias, so
  `agent-tooling` reaches a plugin's own `agents/`, `rules/`, `commands/` and `hooks/`.

### Fixed

- **Finding a task's acceptance.** `board-check moved` and `close-task` used
  `git log --follow`, and git's rename and copy detection paired one task file with
  another because board files look alike, so a new task could inherit an older task's
  criteria. Acceptance is now the commit that first added the task's own id under
  `backlog/tasks/`.
- **`#` inside a word** no longer hides the rest of a command from the guard.

### Changed

- **Each principle has one home.** The skills and rules no longer restate what
  `constraints.md` says: closing as a separate decision, delegating for scale, sizing
  never by time, small work needing no plan, stuck as a reason to stop, one case before
  a library, and the pragmatism line each rule repeated. `agent-tooling` keeps only what
  is specific to authoring extensions.
- **`capture-intent`** triggers on work bigger than a handful of tool calls or on a
  request to put it on the board, not on every new idea.
- **`agent-tooling`** drops "context engineering is a first-class discipline" and says
  when an MCP server earns its place instead of "favour CodeAct".
- **The board rule** no longer lists allowed values and section names that
  `board-check` asserts and the step skills write.
- **`delegate-work`** has no model table: it runs `board-check route`, and a sweep a
  script can do needs no model.

### Kept on purpose

- **The checkable lines of `rules/python-tests.md`** move to 0.5.0 with the rest of the
  Python enforcement.

## 0.4.1

- **A reviewer can no longer close a task against criteria it reworded.** `close-task`
  and `board-check close` compare the criteria's wording and the `finish-moved` label
  with the last commit, and refuse if either changed: ticks are the only change a review
  can make to the finish line. A task whose file was never committed is refused too.
  The guard already blocked the `backlog` commands that reword criteria; this holds when
  the file is changed some other way, because the check reads the file, not the
  command.
- **A moved finish line is committed before review,** with the label and a note, by
  whoever moved it. The board rule and `close-work` say so.

## 0.4.0

The checks the skills used to describe are scripts now, and the close has an agent.

### Removed

- **The `work-loop` skill.** The order of the steps and the principles that ran it are
  in `constraints.md`. New work starts at `philosophy:capture-intent`.
- **The `board` skill.** What each key means is now `rules/board.md`, the allowed values
  are `board-check`, and the examples are `docs/board-examples.md`.

### Added

- **`scripts/board-check`:** ready, plan, spec with coverage, close, sizes, moved finish
  lines, and config, as text or JSON, exiting 0, 1, or 2.
- **`scripts/close-task`:** refuses unless every criterion is ticked, every child is
  done, and a moved finish line is labelled; then sets `Done`, appends the notes, and
  commits the task file alone.
- **`agents/reviewer.md`:** reviews and closes a task. No edit tools, Opus at low effort,
  with `close-work` preloaded as its method.
- **`hooks/guard.py`:** denies setting `Done` by hand, asks the person before
  `close-task` runs outside the reviewer, and keeps the reviewer's shell off writes and
  off `backlog` commands that change a task. `hooks/shellwords.py` reads the commands
  for it and for the context hook: several lines, heredocs, `sh -c`, `env`, `npx`.
- **`rules/board.md`,** delivered on the first touch of `backlog/` or the first
  `backlog` command.
- **`rules/code-design.md`:** "Every choice tells the reader something", moved out of the
  constraints and loaded for source files in owner mode only.

### Changed

- **The context hook** takes the mode from the touched file's repository, not the
  session's. It asks git only when an owner-only rule matched, once per directory, and
  prints a rule before recording it as delivered. It resets on `startup` as well as
  `clear` and `compact`, matches `owners.txt` without regard to case, and skips a rule
  whose `paths` is not a list, saying why.
- **The work loop** runs in a repository I own or one that already has a board. In a
  guest repository without one, its own process governs.
- **`close-work`** holds the reviewer's whole method, and its description no longer
  competes with the reviewer agent for "review this task".
- **Descriptions:** `record-decision` is scoped to work on the board. Filing a finding
  belongs to `capture-intent` and deciding whether it earns a task to `close-work`.
  `python-idioms` no longer keys on who owns the repository.
- **`delegate-work`** no longer says the subagent budget is enforced; it says to set it.
- **`idioms.md`** says DOC501 and DOC502 need ruff's preview mode, as the rule does.
- **The board examples** cite their requirements, which `board-check plan` caught.

### Kept on purpose

- **The C4 line stays in the constraints.** It decides the format before any `.c4` file
  exists, so a rule on those files would arrive too late.
- **"A review comment says what to change and why" stays in the constraints.** It
  applies to every review, and `close-work` now covers board tasks only.
- **Spelling, dashes, and the `main` branch stay as lines** until 0.5.0 makes them
  checks.

## 0.3.0

Specs (`write-spec`), the usage feedback from bh-02, and the authoring-kit review.

## 0.2.0

One small skill per step of the work loop, following Anthropic's plays.

## 0.1.0

The constraints, the Python and agent-tooling rules, and the hook that delivers them.
