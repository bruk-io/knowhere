# Lambdas, method references and streams

Items 42, 43, 45 and 46.

## Lambda or anonymous class (item 42)

Use a lambda for any functional interface. Keep an anonymous class only when the type is an abstract class or has several abstract methods, or when the body needs `this` to mean the object itself or needs its own fields. Unchanged on JDK 25.

```java
import java.util.Comparator;

class Sorting {
    // avoid
    static final Comparator<String> BY_LENGTH_OLD = new Comparator<String>() {
        @Override public int compare(String a, String b) { return Integer.compare(a.length(), b.length()); }
    };

    // prefer
    static final Comparator<String> BY_LENGTH = Comparator.comparingInt(String::length);
}
```

Enforcement: heuristic, `anon-class-single-method`. It cannot tell an abstract class (a `TimerTask`) from an interface, so treat a hit as a prompt to look. Error Prone `UnnecessaryAnonymousClass` is narrower.

## Method reference or lambda (item 43)

Use the reference when it is shorter and clearer. Keep the lambda when the reference is longer or less clear, or when a lambda avoids an overload ambiguity. `Predicate.not(String::isBlank)` makes a negated reference clean.

Enforcement: PMD `LambdaCanBeMethodReference` (an expression lambda that only calls one method, passing all its parameters in order); Error Prone `UnnecessaryMethodReference`.

## Standard functional interfaces (item 44 lives in the API skill)

Reach for `java.util.function` before declaring a type. See `nonstandard-functional-type` for the check; the design side is in designing-java-apis.

## Stream or loop (item 45)

A pipeline suits transforming, filtering, grouping and folding. Use a loop for index-heavy work, state spread over several variables, `break` or `return` out of nested levels, and checked exceptions in the body. Newer operations widen what fits a pipeline:

| Operation | Since | Use |
|---|---|---|
| `takeWhile`, `dropWhile`, three-argument `iterate` | 9 | Prefix, suffix and bounded generation |
| `Collectors.teeing` | 12 | Two results from one pass |
| `Stream.toList()`, `mapMulti` | 16 | Short result lists; each element becomes zero to a few |
| Gatherers (`windowFixed`, `windowSliding`, `fold`, `scan`, `mapConcurrent`) | 24 | Stateful or short-circuiting intermediate steps |

`mapMulti` beats `flatMap` when each element yields a few results, because `flatMap` allocates a stream per element. Write a custom gatherer only when no built-in operation gives the step; it is not a default.

```java
import java.util.List;
import java.util.function.Predicate;
import java.util.stream.Gatherers;

class Pipelines {
    record Item(String sku, int qty) {}

    static List<String> skus(List<Item> items) {
        return items.stream().map(Item::sku).filter(Predicate.not(String::isBlank)).toList();
    }

    static List<List<Integer>> pairs(List<Integer> in) {
        return in.stream().gather(Gatherers.windowFixed(2)).toList();   // JDK 24 and later
    }

    static List<Integer> twice(List<Integer> in) {
        return in.stream().<Integer>mapMulti((x, sink) -> { sink.accept(x); sink.accept(x); }).toList();
    }
}
```

Enforcement: judgement. Error Prone `StreamResourceLeak` covers streams over closeable sources (close them, for example `Files.lines` in try-with-resources).

## Side-effect-free pipelines (item 46)

Lambdas in a pipeline are stateless and do not touch outside state. The terminal operation produces the result (`collect`, `toList`, `reduce`); `forEach` only reports. For two results in one pass, use `Collectors.teeing`.

The three ways to collect a list differ, and the choice is about these properties, not length. All three were run on JDK 25:

| Call | Null elements | Mutable | Guarantee |
|---|---|---|---|
| `Stream.toList()` | allowed | no (`UnsupportedOperationException`) | unmodifiable |
| `Collectors.toUnmodifiableList()` | `NullPointerException` | no | unmodifiable, null-hostile |
| `Collectors.toList()` | allowed | yes today (an `ArrayList`) | none: type, mutability and thread-safety unspecified |

Do not rely on the mutability of `Collectors.toList()`. When the caller needs a mutable list, say so with `new ArrayList<>(stream.toList())` or `Collectors.toCollection(ArrayList::new)`.

```java
import java.math.BigDecimal;
import java.util.ArrayList;
import java.util.List;
import java.util.stream.Collectors;

class Collecting {
    record Item(int qty, BigDecimal price) {}

    // avoid: a side effect standing in for the terminal operation
    static List<String> nonBlankOld(List<String> in) {
        List<String> out = new ArrayList<>();
        in.stream().filter(s -> !s.isBlank()).forEach(s -> out.add(s));
        return out;
    }

    // prefer
    static List<String> nonBlank(List<String> in) {
        return in.stream().filter(s -> !s.isBlank()).toList();
    }

    static String summary(List<Item> items) {
        return items.stream().collect(Collectors.teeing(
            Collectors.summingInt(Item::qty),
            Collectors.mapping(Item::price, Collectors.reducing(BigDecimal.ZERO, BigDecimal::add)),
            (q, total) -> q + " units, " + total));
    }
}
```

Enforcement: `stream-foreach-collects` (a `forEach` that adds to an outside collection; a thread-safe sink is a false positive) and `collectors-tolist` (a modernisation hint, not an auto-fix, since the replacement changes mutability and null behaviour). Error Prone `ReturnValueIgnored`, `StreamToIterable`.

Parallel streams belong to writing-concurrent-java; do not add `.parallel()` here.
