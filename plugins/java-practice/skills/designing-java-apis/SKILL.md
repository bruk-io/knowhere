---
description: Shapes Java APIs for JDK 25 - how collaborators arrive, declared field, parameter and return types, generics and wildcards, functional interfaces, argument checks and copies, overloads and varargs, return types (collections, streams, `Optional`), exceptions, doc comments, names and reflection. Load this before writing, reviewing, refactoring or advising on any Java method signature, public API, exception design or doc comment, even a small one. Without it Claude flags `Optional` on a Spring MVC `@RequestParam` or `@PathVariable` (Spring's documented way to make it optional) while missing it on fields and ordinary parameters, copies a Hibernate entity collection with `List.copyOf` (breaking change tracking and lazy loading), forgets that a `copyOf` result throws on `contains(null)`, overloads one name with two functional interfaces (every lambda caller gets an ambiguity error), returns a `Stream` that callers iterate twice, leaves an empty `catch (E _)` unexplained, turns Checkstyle Javadoc checks on for `///` comments, and relies on reflective writes to `final` fields that JDK 26 warns on.
---

# Designing Java APIs on JDK 25

The method- and boundary-level practice for Java on JDK 25, the current LTS: Effective Java items 5, 26-33, 44, 47, 49-56, 64, 65, 68 and 69-77, restated for records, sequenced collections, Markdown doc comments, unnamed variables and strong encapsulation, with the framework exceptions that override them. Items are cited by number only. Preview features in 25 are never the recommendation.

## Where to look

Read the reference for the situation in front of you before writing or judging the code.

| Situation | Read |
|---|---|
| A class that builds its own collaborators or reads statics; field, parameter and return types; sequenced types; JPA-mapped collection types | [collaborators-and-declared-types.md](references/collaborators-and-declared-types.md) |
| Raw types, unchecked warnings, arrays versus lists, wildcards, generic varargs, `Class<T>` keys, `Function<T, Boolean>` and other functional-interface choices | [generics-and-functional-types.md](references/generics-and-functional-types.md) |
| Argument checks, copying collections in or out, `List.copyOf`, boolean flags, long parameter lists, overloads, varargs | [method-signatures.md](references/method-signatures.md) |
| Returning a collection, a stream, an empty result or an `Optional`; `Optional` parameters in controllers | [return-values.md](references/return-values.md) |
| Checked or unchecked, which exception to throw, wrapping causes, messages, `@throws`, empty catch blocks, validation before `super(...)` | [exceptions.md](references/exceptions.md) |
| Doc comments, `///` versus `/** */`, record accessor names, `_`, module names | [documentation-and-naming.md](references/documentation-and-naming.md) |
| `setAccessible`, `Class.forName`, method handles, libraries writing `final` fields | [reflection.md](references/reflection.md) |

## Traps that matter most

- **`Optional` is for results.** Never a field, a collection element or an ordinary parameter, and never `null`. The exception is a Spring MVC controller parameter bound with `@RequestParam`, `@RequestHeader` or `@PathVariable`: leave that `Optional` alone.
- **`List.copyOf` is not a drop-in copy.** It rejects null elements, its result throws on `contains(null)` and `indexOf(null)`, and it is unmodifiable. Never apply it to a JPA entity's collection: Hibernate needs its own mutable persistent collection there.
- **Fields, parameters and returns are interface types,** with a sequenced interface where order is the contract; a JPA-mapped collection keeps the interface type Hibernate documents. Locals and `var` belong to the writing-java-method-bodies skill: [locals-and-loops.md](../writing-java-method-bodies/references/locals-and-loops.md).
- **Same-arity overloads with different functional interfaces in one position are ambiguous** for every lambda caller. Give the methods different names.
- **Return a collection unless the result is lazy, huge or one-shot.** A `Stream` is not `Iterable` and cannot be iterated twice.
- **Checked exceptions do not pass through lambdas and streams.** Use them only when the caller can recover; translate low-level exceptions and keep the cause.
- **An empty catch needs a comment, even with `_`.** Every linter flags an empty `catch (E _)`.
- **Constructors validate before `super(...)` on JDK 25** (JEP 513); no static helper in the `super` call is needed.
- **`///` doc comments break Checkstyle's Javadoc checks,** which report documented code as undocumented. Pick one comment style per module.
- **Record accessor names and bean-property consumers** are in the designing-java-types skill: [records-and-immutability.md](../designing-java-types/references/records-and-immutability.md), item 16.
- **No reflective writes to `final` fields and no `setAccessible(true)` on code you do not own.** JDK 26 warns on final-field mutation and `deny` is the announced future default; bind through constructors so Jackson and Mockito do not need it either.

## Checking the result

The plugin's ast-grep rules (`checks/ast-grep/rules/<id>.yml`) cover the mechanical part. Every hit is a prompt for review, not an automatic fix.

| Concern | Check ids and linter rules |
|---|---|
| Collaborators and declared types | `hardwired-dependency`; PMD `LooseCoupling`; Error Prone `NonApiType` |
| Generics and functional types | javac `-Xlint:rawtypes,unchecked,varargs` with `-Werror`; `nonstandard-functional-type`; Error Prone `FunctionalInterfaceClash` |
| Signatures | javac `-Xlint:overloads`; `record-collection-component-no-copy`; SpotBugs `EI_EXPOSE_REP`/`EI_EXPOSE_REP2`; PMD `AvoidThrowingNullPointerException` |
| Return values | `public-returns-stream`, `optional-field-or-parameter`; Error Prone `StreamToIterable`, `ReturnsNullCollection`, `MixedMutabilityReturnType`, `NullableOptional` |
| Exceptions | `empty-catch`; Error Prone `UnusedException`, `CheckedExceptionNotThrown`, `ThrowsUncheckedException`; PMD `PreserveStackTrace`, `AvoidThrowingRawExceptionTypes` |
| Docs and names | javac `-Xdoclint:missing`, `-Xlint:module`; `record-getter-name`; Checkstyle naming checks (Javadoc checks only on `/** */` modules) |
| Reflection | `java-set-accessible-true`, `java-class-forname-internal`; PMD `AvoidAccessibilityAlteration`; on JDK 26, tests with `--illegal-final-field-mutation=deny` |

Judgement stays with the reviewer: whether a caller can recover from a failure, whether arguments travel together, whether a result should be lazy, whether a public method validates enough, and whether a reflective call could be an interface. The setting-up-java-checks skill adopts these checks into a Maven or Gradle build.
