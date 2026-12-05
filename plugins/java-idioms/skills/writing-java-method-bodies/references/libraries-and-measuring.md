# Using the libraries, and measuring before optimising

Items 59 and 67, and the non-boxing side of item 6.

## Check the JDK first (item 59)

Before writing a helper, look for the JDK method. API worth knowing, with the release that added it (each checked by compiling against `--release N`):

| Need | API | Since |
|---|---|---|
| Immutable collections | `List.of`, `Set.of`, `Map.of`, `Map.entry` | 9 |
| Immutable copy | `List.copyOf`, `Collectors.toUnmodifiableList` | 10 |
| Bounds and null defaults | `Objects.checkIndex`, `Objects.requireNonNullElse` | 9 |
| Streams of bytes | `InputStream.readAllBytes`, `transferTo` | 9 |
| Files and paths | `Files.readString`, `Files.writeString`, `Path.of` | 11 |
| Text | `String.strip`, `isBlank`, `lines`, `repeat` | 11 |
| Negated predicate | `Predicate.not` | 11 |
| HTTP | `java.net.http.HttpClient` | 11 |
| Formatting | `String.formatted`, text blocks | 15 |
| Random, hex | `RandomGenerator`, `HexFormat` | 17 |
| Division rounding up | `Math.ceilDiv` | 18 |
| Sleeping | `Thread.sleep(Duration)` | 19 |
| Ends of a sequence | `getFirst()`, `getLast()`, `reversed()` | 21 |
| Clamping | `Math.clamp` | 21 |

Prefer `ThreadLocalRandom` or `RandomGenerator` over `Math.random` in new code. A hand-rolled `Collections.unmodifiableList(new ArrayList<>(x))` is `List.copyOf(x)`. `Vector`, `Hashtable` and `StringBuffer` have replacements (`ArrayList`, `HashMap`, `StringBuilder`).

Exception: code that must build with `--release 8` cannot use the newer rows.

```java
import java.util.List;
import java.util.Objects;
import java.util.concurrent.ThreadLocalRandom;

class Helpers {
    // avoid: hand-rolled
    static int clampOld(int v, int lo, int hi) {
        return Math.max(lo, Math.min(hi, v));
    }

    // prefer
    static int clamp(int v, int lo, int hi) {
        return Math.clamp(v, lo, hi);
    }

    static String label(String name) {
        return Objects.requireNonNullElse(name, "unnamed").strip();
    }

    static List<String> snapshot(List<String> live) {
        return List.copyOf(live);
    }

    static int roll() {
        return ThreadLocalRandom.current().nextInt(1, 7);
    }
}
```

Enforcement: judgement, since no checker knows the general "the JDK now has this" mapping. Error Prone `JdkObsolete`, `DefaultCharset` and `JavaTimeDefaultTimeZone`; PMD `ReplaceHashtableWithMap` and `ReplaceJavaUtilVector`. Pattern-per-API ast-grep rules are possible but unwritten.

## Other needless allocation (item 6)

`new String("abc")` makes a distinct object (`new String("a") == "a"` is false on 25): write the literal. A `Pattern` compiled inside a loop or a hot method (`String.matches` compiles one every call) belongs in a `private static final Pattern`. Boxing is in boxing-and-value-classes.md.

## Measure before optimising (item 67)

Write the clear code first. Change code for speed only after measuring a real run, and measure again after.

- Find where time goes with JFR, which is open source and in the JDK (JEP 328, 11) with a target overhead of at most 1% out of the box. Record with `java -XX:StartFlightRecording:filename=rec.jfr,settings=profile ...` (or `jcmd <pid> JFR.start` on a running JVM), then read it with `jfr print --events jdk.ExecutionSample rec.jfr` or open it in JDK Mission Control. JDK 25 adds method timing and tracing (JEP 520, final). CPU-time profiling (JEP 509) is experimental and Linux only; do not make it the default.
- Compare alternatives with JMH, the OpenJDK harness. Naive timing loops are fooled by JIT compilation, dead-code elimination and warmup, and JMH does not remove the need to think about benchmarking pitfalls. Its Maven archetype is the recommended start.
- Without a measurement, a claim of "faster" is a guess. Say what was measured and on what.

Enforcement: judgement. No checker detects premature optimisation.
