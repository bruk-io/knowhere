# Enums, enum collections, annotations and marker types

Item numbers refer to Effective Java, 3rd edition.

## Switch expressions make a new enum constant a compile error, unless the enum comes from another build (Effective Java, item 34)

**Practice on JDK 25.** Use an enum, never a group of `int` or `String` constants. Switch over it with a switch expression that lists every constant and has no `default` when the enum ships with the switch: a `default` there hides constants added later, exactly as on a sealed type. Over an enum that can be newer at run time than at compile time (JDK enums, `provided` dependencies, another library's enum in library code), keep a `default` that decides what an unknown constant means. The full rule is in [sealed-hierarchies-and-switches.md](sealed-hierarchies-and-switches.md), "Separate compilation".

**What changed.** Switch expressions (14) must be exhaustive, so a new constant is a compile error at every switch expression in the build. Since JDK 21, a switch expression over an enum that meets an unknown constant throws `MatchException`; an old-style switch statement skips every branch silently. An enum can implement a sealed interface, so its constants can be one branch of a sealed hierarchy, and an enum whose constants have bodies is itself implicitly sealed.

**Example.** Avoid (a new constant silently gets weight 3):

```java
enum Level { LOW, MID, HIGH }

final class Weights {
    static int weight(Level level) {
        switch (level) {
            case LOW: return 1;
            case MID: return 2;
            default: return 3;
        }
    }
}
```

Prefer, when `Level` is compiled with this switch:

```java
enum Level { LOW, MID, HIGH }

final class Weights {
    static int weight(Level level) {
        return switch (level) {
            case LOW -> 1;
            case MID -> 2;
            case HIGH -> 3;
        };
    }
}
```

Keep a `default` when the JDK at run time may have constants this code never saw:

```java
import javax.lang.model.SourceVersion;

final class Labels {
    static String label(SourceVersion version) {
        return switch (version) {
            case RELEASE_21 -> "21 (LTS)";
            case RELEASE_25 -> "25 (LTS)";
            default -> version.name();
        };
    }
}
```

**Enforcement.** javac checks switch expressions over enums for exhaustiveness. PMD `ExhaustiveSwitchHasDefault` flags a `default` in an enum switch that already covers every constant. Error Prone `MissingCasesInEnumSwitch` (on by default) and `UnnecessaryDefaultInEnumSwitch` (off by default in 2.53.0; enable it). Checkstyle `MissingSwitchDefault` pushes the other way on old-style switch statements; write switch expressions instead. Every flagged `default` needs the separate-compilation check before it goes; never remove one automatically. A group of `static final int` constants that should be an enum is judgement.

## `EnumOrdinal` flags code that reads meaning from `ordinal()` (Effective Java, item 35)

**Practice on JDK 25.** Store a number associated with a constant in a final field set by the enum's constructor. Never derive it from `ordinal()`.

**Enforcement.** Error Prone `EnumOrdinal` (calls to `ordinal()` and reliance on `values()` order), `ImmutableEnumChecker` (enum fields should be final and deeply immutable). Suppress `EnumOrdinal` only inside the enum's own ordering helpers.

## `EnumSet` for option sets; `bit-field-constant` finds shifted masks (Effective Java, item 36)

**Practice on JDK 25.** Represent a set of options as `EnumSet<Flag>`, not as an `int` built from bit masks.

**Enforcement.** `bit-field-constant` (ast-grep heuristic: two or more adjacent constants initialised with `1 << n`; it also matches size constants such as `KB` and `MB`, and protocol or native masks are legitimate). PMD `UseEnumCollections` reports `HashSet` and `HashMap` keyed by an enum.

## `EnumMap`, including as the map factory for `groupingBy` (Effective Java, item 37)

**Practice on JDK 25.** Key data by an enum with `EnumMap<K, V>`, never with an array indexed by `ordinal()`. In a stream, pass `() -> new EnumMap<>(K.class)` as the map factory to `Collectors.groupingBy`.

**Example.**

```java
import java.util.EnumMap;
import java.util.List;
import java.util.Map;
import java.util.stream.Collectors;

enum Stage { DRAFT, REVIEW, DONE }

record Task(String title, Stage stage) {}

final class Board {
    static Map<Stage, List<Task>> byStage(List<Task> tasks) {
        return tasks.stream().collect(Collectors.groupingBy(
            Task::stage, () -> new EnumMap<>(Stage.class), Collectors.toList()));
    }
}
```

**Enforcement.** Error Prone `EnumOrdinal`, PMD `UseEnumCollections`.

## A shared interface opens an enum family; a sealed one closes it (Effective Java, item 38)

**Practice on JDK 25.** When callers should be able to add their own constants, have the enum implement a shared interface and accept the interface. When the set of enums is meant to be closed, make that interface `sealed` and list the enums in `permits`.

**Example.**

```java
sealed interface Discount permits StandardDiscount, SeasonalDiscount {
    long applyTo(long cents);
}

enum StandardDiscount implements Discount {
    NONE(0), STAFF(20);

    private final int percent;

    StandardDiscount(int percent) { this.percent = percent; }

    @Override public long applyTo(long cents) { return cents - cents * percent / 100; }
}

enum SeasonalDiscount implements Discount {
    WINTER_SALE;

    @Override public long applyTo(long cents) { return Math.max(0, cents - 500); }
}
```

**Enforcement.** Judgement.

## Tools you write find their targets by annotation (Effective Java, item 39)

**Practice on JDK 25.** Mark elements for tools and frameworks with annotations, never with name prefixes such as `testFoo`. Current frameworks already work this way; the rule matters when you write the tool.

**Enforcement.** Judgement.

## javac never reports a missing `@Override`; Error Prone or PMD does (Effective Java, item 40)

**Practice on JDK 25.** Put `@Override` on every method that overrides or implements one, including interface implementations and record accessors you declare explicitly.

**Enforcement.** Error Prone `MissingOverride` or PMD `MissingOverride`. javac has no such check, and Checkstyle `MissingOverride` only checks methods that use `{@inheritDoc}`; do not rely on it. Suppress on generated code.

## A marker interface when code needs the type; a sealed interface for a closed family (Effective Java, item 41)

**Practice on JDK 25.** Use a marker interface when you need a type for the marked objects, as a parameter or return type. For a closed family, use a sealed interface.

**Enforcement.** Judgement. Checkstyle `InterfaceIsType` allows marker interfaces by default.
