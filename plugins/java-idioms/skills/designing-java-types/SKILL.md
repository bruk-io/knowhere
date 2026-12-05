---
description: Shapes Java types for JDK 25 - records versus classes, sealed interfaces with exhaustive switches, enums, final versus open classes, equals, hashCode and toString, immutability, factories, builders, singletons and nesting. Load this before writing, reviewing, refactoring or advising on any Java class, record, enum, interface or type hierarchy, even a small one. Without it Claude makes a Spring bean or JPA entity `final` (a startup failure, or a `final` method that silently runs without its transaction), turns a published type that must evolve into a record (adding a component breaks every record pattern), drops `default` from a switch over an enum or sealed type that comes from the JDK or another build (MatchException at run time), overrides only `equals` on a record, gives a record an array component, lets a generated `toString` log a password, and reaches for value classes, withers or other features JDK 25 does not have.
---

# Designing Java types on JDK 25

The type-level practice for Java on JDK 25, the current LTS: Effective Java items 1-4, 10-25 and 34-41, restated for records, sealed types, pattern switches and modules, with the framework exceptions that override them. Items are cited by number only. Preview features in 25 are never the recommendation.

## Where to look

Read the reference for the situation in front of you before writing or judging the code.

| Situation | Read |
|---|---|
| Plain data, a DTO, a value type, converting a class to a record, copying mutable components, checking invariants in the constructor | [records-and-immutability.md](references/records-and-immutability.md) |
| `equals`, `hashCode`, `toString`, `Cloneable`, `compareTo`; equality on a JPA entity | [object-methods.md](references/object-methods.md) |
| Static factories, builders, singletons, utility classes | [creating-instances.md](references/creating-instances.md) |
| `final`, open or `sealed`; Spring, JPA or Mockito classes; extending a JDK class; interface or abstract class; adding a `default` method | [inheritance-and-interfaces.md](references/inheritance-and-interfaces.md) |
| A kind or type field; "one of N shapes"; a switch over a sealed type or enum and whether its `default` stays | [sealed-hierarchies-and-switches.md](references/sealed-hierarchies-and-switches.md) |
| Constants, enum switches, `ordinal()`, bit flags, `EnumMap`, `@Override`, marker interfaces | [enums-and-annotations.md](references/enums-and-annotations.md) |
| Access modifiers, `module-info.java` exports, nested and inner classes, several types in one file | [visibility-and-nesting.md](references/visibility-and-nesting.md) |

## Traps that matter most

- **Framework classes stay open.** A Spring bean that is proxied (`@Configuration`, or carrying `@Transactional`, `@Cacheable`, `@Async`, `@Validated` or an aspect) and a JPA `@Entity` or `@MappedSuperclass` must not be `final`, and neither may their public methods: a final class fails at startup, a final method is silently not advised. `final-on-proxied-type` reports the mistake. Default every other class to `final` or `sealed`, and treat a missing `final` as a decision, never an automatic fix.
- **Records are not for published types that evolve.** Adding a component breaks every record pattern that deconstructs the type, and no extra constructor repairs that. Publish a final class with factories; keep records for data whose shape is the contract or that stays inside the module.
- **`default` depends on where the type comes from.** Over a sealed type or enum compiled with the switch, leave `default` out so a new variant is a compile error. Over a JDK enum, a `provided` dependency, or another library's type in library code, keep a `default` that decides what an unknown value means: an old switch meeting a new variant throws `MatchException`, and an old-style statement runs no branch at all.
- **A record that overrides `equals` overrides `hashCode` too,** or normalises in the compact constructor instead. Error Prone, SpotBugs and javac do not report a record with only `equals`.
- **Records are shallowly immutable.** A mutable component stays mutable, an array component keeps identity `equals`, and an accessor read inside the compact constructor sees unassigned fields. How to copy at the boundary, and why a JPA entity's collections are never copied, is in the designing-java-apis skill: [method-signatures.md](../designing-java-apis/references/method-signatures.md), item 50.
- **The generated `toString` prints every component,** secrets included. Override it on any record holding a password, token or personal data.
- **Record accessors are `name()`, not `getName()`.** Bean-property consumers (templates, expression languages, `BeanUtils.copyProperties`, getter-configured mappers) lose the property at run time when a class becomes a record.
- **JPA entity equality** uses a natural key, or a generated id compared only when both are non-null with a constant `hashCode`, through `instanceof` and getters because of lazy proxies.
- **JDK 25 has no value classes, withers or primitive patterns.** Do not add `--enable-preview`. A record past about five components gets a builder that calls the canonical constructor.
- **Lazy holders and double-checked fields** are in the writing-concurrent-java skill: [lazy-initialisation.md](../writing-concurrent-java/references/lazy-initialisation.md), item 83.

## Checking the result

The plugin's ast-grep rules (`checks/ast-grep/rules/<id>.yml`) cover the mechanical part. Every hit is a prompt for review, and none is an automatic fix.

| Concern | Check ids and linter rules |
|---|---|
| `final` on a class Spring or JPA subclasses | `final-on-proxied-type` |
| Class open by accident | `class-not-final-or-sealed`, `stateless-abstract-class`, `extends-jdk-collection`; javac `-Xlint:this-escape` |
| Records | `class-with-equals-maybe-record`, `record-collection-component-no-copy`, `record-secret-component-without-tostring`; SpotBugs `EI_EXPOSE_REP`/`EI_EXPOSE_REP2`; Error Prone `ArrayRecordComponent`, `RecordAccessorInCompactConstructor` |
| `equals` and `hashCode` | PMD `OverrideBothEqualsAndHashcode` or Checkstyle `EqualsHashCode` (the only ones that see records); Error Prone `EqualsGetClass`, `InconsistentHashCode` |
| Switches and hierarchies | `default-in-pattern-switch`, `instanceof-chain`; PMD `ExhaustiveSwitchHasDefault`; Error Prone `UnnecessaryDefaultInEnumSwitch` (off by default; enable it) |
| Cloning, ordering, enums, singletons | `implements-cloneable`, `compareto-subtraction`, `bit-field-constant`, `mutable-static-singleton`; Error Prone `EnumOrdinal`, `MissingOverride` |

Judgement stays with the reviewer: whether a type is published, whether a type ships with the switch over it, whether a framework proxies a class, and whether a record's equivalence is the right one. The setting-up-java-checks skill adopts these checks into a Maven or Gradle build.
