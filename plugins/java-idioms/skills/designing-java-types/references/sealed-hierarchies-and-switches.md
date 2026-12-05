# Sealed hierarchies, pattern switches and the `default` question

Replacing a type tag with a sealed interface of records, switching over it, and deciding whether that switch may leave out `default`. Item numbers refer to Effective Java, 3rd edition.

## A sealed interface of records with an exhaustive switch replaces a kind field and most visitors (Effective Java, item 23)

**Practice on JDK 25.** Never write a class with a kind or type field and conditionals on it. Model each variant as a record implementing a sealed interface. Write operations as an exhaustive `switch` over the interface, or as an interface method when the operation is intrinsic to the type. Leave `default` out of that switch only when the switch is always recompiled against the version of the type it runs with (next section).

**Why.** Records (16), sealed types (17), pattern matching for `switch` (JEP 441) and record patterns (JEP 440, both final in 21) together give a sum type the compiler checks. Each variant carries only its own fields, so there are no unused fields and no invalid combinations; the type is the tag; and the switch is checked for exhaustiveness. The same tools replace most visitors: a pattern switch gives the exhaustiveness and dispatch a visitor was built for, with less code, and record patterns nest. Adding a variant means touching every switch, which the compiler lists for you; adding an operation touches no data type. Keep plain interface methods when the behaviour belongs to the type and the hierarchy is open; use a sealed switch when the operations are many, ad hoc, or defined by consumers.

**What exhaustiveness gives you, and its rules.**
- With a sealed selector type and unguarded cases covering every permitted subtype, the switch compiles without `default`, and adding a variant makes every such switch fail to compile until it handles it.
- Only unguarded patterns count toward coverage: a `case X x when ...` does not. Keep an unguarded case per subtype.
- Order specific cases before general ones; a dominated label is a compile error.
- A `null` selector throws `NullPointerException` unless a `case null` is present; `default` does not match `null` unless written `case null, default`.
- Record patterns nest (`case Add(Num(var a), Num(var b))`), and exhaustiveness is still checked over the component types. Name unused components `_` (unnamed patterns, final in 22).
- A switch expression, or a switch statement with patterns or a `null` label, must be exhaustive. If no label matches at run time, for example after the hierarchy changed under separately compiled code, it throws `MatchException`.
- `default`, or `case Object o`, makes the compiler silent: a new variant falls into it, often as a silent wrong answer. Where several variants share a fallback, list them in one case instead.

**Preview in 25, not a default.** Primitive types in patterns, `instanceof` and `switch` (JEP 507) need `--enable-preview`. Write nothing that depends on them.

**Example.** Avoid (tagged class):

```java
final class ParseOutcome {
    enum Status { OK, ERROR }

    final Status status;
    int value;       // OK only
    int offset;      // ERROR only
    String reason;   // ERROR only

    ParseOutcome(Status status) { this.status = status; }

    String report() {
        return switch (status) {
            case OK -> "value " + value;
            case ERROR -> "bad input at " + offset + ": " + reason;
        };
    }
}
```

Prefer:

```java
sealed interface ParseResult permits Parsed, Rejected {}

record Parsed(int value) implements ParseResult {}
record Rejected(int offset, String reason) implements ParseResult {}

final class Reports {
    static String report(ParseResult result) {
        return switch (result) {
            case Parsed(int v) -> "value " + v;
            case Rejected(int at, String why) -> "bad input at " + at + ": " + why;
            // no default: a third variant is a compile error here
        };
    }
}
```

Avoid (the `default` swallows the next variant, a partial parse say):

```java
sealed interface ParseResult permits Parsed, Rejected {}

record Parsed(int value) implements ParseResult {}
record Rejected(int offset, String reason) implements ParseResult {}

final class Checks {
    static boolean usable(ParseResult result) {
        return switch (result) {
            case Parsed _ -> true;
            default -> false;
        };
    }
}
```

## Separate compilation: when `default` must stay

This rule applies to every switch over a sealed type or an enum (item 34 in [enums-and-annotations.md](enums-and-annotations.md) relies on it).

Leaving out `default` is safe only when adding a variant forces the switch to recompile. Checked on JDK 25: a switch expression over an enum or sealed interface, compiled before a constant or permitted record was added and run against the new version, throws `MatchException`; an old-style `case FREE:` switch statement over the enum silently runs no branch.

- **No `default`:** the type ships with the switch. It is in the same build, or it is a dependency the application compiles against and bundles, so an upgrade turns a new variant into a compile error.
- **Keep a `default`:** the runtime can carry a newer version of the type than the switch was compiled against. That covers JDK types (code compiled on 21 runs on 25, and `javax.lang.model.SourceVersion` gains a constant every release), `provided` dependencies the platform supplies, and any type from another library when the switch is in library code, because the application picks that library's version. Make the `default` decide what an unknown value means: a safe fallback if one exists, otherwise throw an exception that names the value.

Never remove a `default` automatically: a tool cannot see where the selector's type comes from.

## Enforcement

- `default-in-pattern-switch` (ast-grep: `default` in a switch whose other cases are type or record patterns). It has no type information, so it also matches a `default` that is required (an open interface as selector); check where the type comes from before acting on a hit.
- PMD `ExhaustiveSwitchHasDefault` flags `default` in a sealed switch written with type patterns, and in an enum switch that covers every constant, but misses the same sealed switch written with record patterns, so keep the ast-grep rule as well. PMD `NonExhaustiveSwitch` is silent on an exhaustive sealed switch with no `default`.
- Checkstyle `MissingSwitchDefault` and SpotBugs `SF_SWITCH_NO_DEFAULT` are silent on an exhaustive pattern switch with no `default`, so they do not push `default` back in.
- `instanceof-chain` (ast-grep: an else-if chain of `instanceof` tests on the same variable, a candidate for a sealed switch; unrelated types are not). Error Prone `IfChainToSwitch` (set `-XepOpt:IfChainToSwitch:EnableSafe=true` to stop it reordering cases), `PatternMatchingInstanceof`, `PreferInstanceofOverGetKind`.
- javac checks every enhanced switch for exhaustiveness; missing cases are a compile error.
- The tagged class itself is judgement. A field named `type`, `kind` or `tag` with a switch on it is a prompt to look.
- Noise: SpotBugs `DLS_DEAD_LOCAL_STORE` reports a dead store on every switch with record patterns, for slots javac creates itself. Filter findings whose variable name starts with `$`.
