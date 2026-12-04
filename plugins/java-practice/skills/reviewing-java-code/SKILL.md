---
description: Reviews Java changes for JDK 25 practice in two passes - the mechanical checks first (the repository's own build, or this plugin's ast-grep pack), then the judgement no check makes, routed by what the change touches. Load before reviewing a Java pull request, diff, class or module, or when asked whether Java code follows good practice, even a small change. Without it a review repeats what a linter already reports, misses the judgement items (a published type turned into a record, a framework class made `final`, a `default` dropped from a switch over another build's type, CPU-bound work on virtual threads, a framework serializer left on its default), and gives findings with no reason or fix.
allowed-tools:
  - Bash(ast-grep scan --config "${CLAUDE_PLUGIN_ROOT}/checks/ast-grep/sgconfig.yml" *)
---

# Reviewing Java code

A review states what to change and why it matters. It never repeats a finding a check already reports, and it never reports a style preference as a defect.

## 1. Run the checks

- If the repository runs its own linters (`mvn verify`, `gradle check`, or the `check` command of its entrypoint), run that and take its findings as they are.
- Run the ast-grep pack over the changed files whether or not the repository adopted it, then drop the findings the repository's checks already gave:
  `ast-grep scan --config "${CLAUDE_PLUGIN_ROOT}/checks/ast-grep/sgconfig.yml" <changed .java files>`
- A `hint` finding is a heuristic. Each rule's note says what it wrongly matches. Report it only after reading the code around it.

## 2. Review the judgement

Load the skill for what the change touches and walk its traps against the diff:

| The change touches | Skill |
|---|---|
| Classes, records, enums, interfaces and hierarchies; `equals`, `hashCode`, `toString`, `compareTo`, `Cloneable`; factories, builders, singletons; nesting, visibility, `module-info` | `designing-java-types` |
| Method signatures and declared types; generics; argument checks and boundary copies; return types (`Optional`, collections, `Stream`); exceptions; doc comments; injection; reflection (`setAccessible`, `Class.forName`, writes to `final` fields) | `designing-java-apis` |
| Method bodies: lambdas and sequential streams, strings, boxing, money, `var`, loops, changes made for speed | `writing-java-method-bodies` |
| Threads, executors, virtual threads, locks, shared state, `CompletableFuture`, context, lazy initialisation, static initialisers, `.parallel()` streams | `writing-concurrent-java` |
| `Serializable`, `ObjectInputStream` and filters, polymorphic JSON, the serializer of a cache, Redis template or session store | `serializing-java-data` |
| Files, sockets, clients, executors' shutdown, off-heap memory, `Cleaner` and `finalize`, listeners, registrations and other long-lived holders such as a cache's lifetime, native code | `managing-java-resources` |

Where a change fits two rows, use both. A cache's lifetime is resources and its serializer is serialization. A parallel stream is concurrency, not method bodies.

Framework classes have exceptions to the general rules. Check the class's annotations (Spring stereotypes, `@Configuration`, `@Transactional`, JPA `@Entity`, Jackson, DGS) before reporting a rule against it.

## 3. Report

One finding per problem, most severe first: the file and line, what to change, why it matters on JDK 25, and whether a check covers it. Say what you could not judge without running the code, such as pinning or a claimed speed-up.
