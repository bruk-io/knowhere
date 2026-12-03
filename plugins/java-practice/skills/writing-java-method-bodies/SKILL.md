---
description: Guides what goes inside a Java method on JDK 25 - lambdas and method references, streams versus loops, string building, boxing and value-based classes, exact arithmetic for money, `var`, reusing the JDK, and measuring before optimising. Load before writing, reviewing, refactoring or advising on the body of any Java method, even a small one. Without it Claude gets these wrong - `var q = new ArrayList<>()` (infers `ArrayList<Object>`), `+=` on a String in a loop, `==` on boxed `Integer`, `double` or `new BigDecimal(0.1)` for money, `Stream.toList()` accepting nulls where `Collectors.toUnmodifiableList()` throws, `forEach` that fills a list, String templates (`STR."..."` does not exist on 25), rewriting a plain `a + b` into a `StringBuilder`, and tuning code nobody measured.
---

# Writing Java method bodies on JDK 25

Covers Effective Java items 6, 42, 43, 45, 46, 57 to 63 and 67, brought up to date for JDK 25 (the current LTS). Preview features are never the default: nothing here needs `--enable-preview`.

## Where to read

| Situation | Reference |
|---|---|
| Lambda or anonymous class, method reference, stream or loop, collecting results, `forEach`, `mapMulti`, Gatherers | [lambdas-and-streams.md](references/lambdas-and-streams.md) |
| Joining, building or formatting strings, text blocks, log messages, "can I use a String template" | [strings.md](references/strings.md) |
| `Integer`, `Long`, `Boolean` in a field, local or comparison; `new Integer(..)`; locking on a wrapper; Valhalla | [boxing-and-value-classes.md](references/boxing-and-value-classes.md) |
| Money, exact decimals, overflow, `double` equality | [exact-arithmetic.md](references/exact-arithmetic.md) |
| `var`, where a local is declared, for-each versus index loops, reverse iteration | [locals-and-loops.md](references/locals-and-loops.md) |
| Writing a helper the JDK may already have; "make it faster"; benchmarks | [libraries-and-measuring.md](references/libraries-and-measuring.md) |

## The traps that matter most

- `var` needs a type on the right. `var q = new PriorityQueue<>()` and `var xs = List.of()` infer `Object` elements. Give the diamond an argument that carries the type, or declare the type.
- A single `a + b + c` is fine and is not rewritten to a builder. `s += x` across loop iterations is quadratic: use `String.join`, `Collectors.joining` or `StringBuilder`.
- There are no String templates on JDK 25 (preview in 21 and 22, then withdrawn). Use a text block with `formatted()`.
- Compare boxed values with `equals`, never `==`. Do not lock on, weakly reference or identity-hash a wrapper, `Optional` or `java.time` value. Never call `new Integer(..)`.
- Money is `BigDecimal` built from a string or `BigDecimal.valueOf`, or `long` minor units. Never `double`, never `new BigDecimal(double)`. Compare `BigDecimal` with `compareTo`.
- `Stream.toList()` is unmodifiable and allows null elements. `Collectors.toUnmodifiableList()` rejects null. `Collectors.toList()` promises neither. Choose on those properties.
- A pipeline computes its result in the terminal operation. `forEach(out::add)` on a stream is a loop written badly.
- Measure with JFR or JMH before any change made for speed. Clear code first.

## Checking the result

ast-grep check ids: `var-with-bare-diamond`, `string-plus-equals-in-loop`, `logger-concat-message`, `string-buffer-new`, `wrapper-constructor`, `boxed-field`, `boxed-accumulator`, `money-as-floating-point`, `anon-class-single-method`, `nonstandard-functional-type`, `stream-foreach-collects`, `collectors-tolist`, `reverse-index-loop`.

Linter rules (Error Prone, PMD 7, SpotBugs, javac) are named in each reference. Enable `-Xlint:all -Werror` (or at least `-Xlint:identity`) and Error Prone `BoxedPrimitiveEquality`, `BigDecimalLiteralDouble` and `UnnecessaryStringBuilder`. Design judgement, such as stream versus loop or what to measure, has no check; review it by hand.
