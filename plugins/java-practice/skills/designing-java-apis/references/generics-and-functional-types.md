# Generics and functional types in signatures

Nothing in JDK 9 to 25 changed these rules; what follows is the practice and the checks that enforce it. Item numbers refer to Effective Java, 3rd edition.

## `-Xlint:rawtypes` with `-Werror` is the check; ast-grep cannot see raw types (Effective Java, item 26)

**Practice on JDK 25.** Never write a raw type. Use `List<?>` when the element type does not matter; `instanceof List<?> l` is fine.

**Enforcement.** javac `-Xlint:rawtypes` with `-Werror`. No ast-grep rule: a pattern cannot tell a raw generic type from a non-generic class without type information. Suppress with `@SuppressWarnings("rawtypes")` on the narrowest element only where a legacy API returns raw types.

## `-Xlint:unchecked`, and a commented suppression on one declaration (Effective Java, item 27)

**Practice on JDK 25.** Compile with `-Xlint:unchecked` and fix every warning. Where a cast is provably safe, put `@SuppressWarnings("unchecked")` on the smallest scope possible, ideally one local declaration, with a comment saying why it is safe.

**Enforcement.** javac `-Xlint:unchecked` with `-Werror`. Whether a suppression is narrow and explained is judgement.

## Arrays and generics still mix badly; `toArray(IntFunction)` and `toList()` make the crossing one call (Effective Java, item 28)

**Practice on JDK 25.** Prefer `List<T>` to `T[]` in generic code: arrays are covariant and keep their element type at run time, generics are invariant and erased, and the two mix badly. `Collection.toArray(IntFunction)` (11) and `Stream.toList()` (16) make conversions short.

**Exceptions.** Varargs, performance-critical primitive arrays, and interop with APIs that take arrays.

**Enforcement.** javac rejects generic array creation. The rest is judgement.

## Records can be generic, and the diamond does not change signature design (Effective Java, items 29 and 30)

**Practice on JDK 25.** Make a class generic rather than making callers cast its results; records may be generic. Make a method generic when its parameters and result share a type. The diamond shortens call sites; it does not change this design rule.

**Enforcement.** Judgement; `-Xlint:unchecked` and `-Xlint:rawtypes` catch the usual symptom (a raw or `Object` signature that needs casts).

## Wildcards go on parameters the method reads or writes, never on return types (Effective Java, item 31)

**Practice on JDK 25.** In parameters, use `? extends T` for an argument the method reads from and `? super T` for one it writes to. Never put a wildcard in a return type: it pushes the wildcard onto every caller.

**Example.**

```java
import java.util.Collection;

final class Transfers {
    private Transfers() {}

    static <T> void copy(Collection<? super T> target, Collection<? extends T> source) {
        target.addAll(source);
    }
}
```

**Enforcement.** Judgement; no checker finds a missing wildcard.

## `@SafeVarargs` is legal on private instance methods since Java 9 (Effective Java, item 32)

**Practice on JDK 25.** A varargs parameter of a generic type risks heap pollution. Annotate the method `@SafeVarargs` only when it neither stores into the varargs array nor lets the array escape. `@SafeVarargs` is allowed on static methods, final instance methods, constructors and, since Java 9, private instance methods.

**Example.**

```java
import java.util.ArrayList;
import java.util.List;

final class Lists {
    private Lists() {}

    @SafeVarargs
    static <T> List<T> concat(List<? extends T>... lists) {
        List<T> result = new ArrayList<>();
        for (List<? extends T> list : lists) result.addAll(list);   // reads only; the array never escapes
        return result;
    }
}
```

**Enforcement.** javac `-Xlint:varargs`; the compiler also checks where `@SafeVarargs` may appear. The lint can warn on a correct delegation such as passing the array straight to `List.of`; suppress that with a comment.

## `Class<T>` keys with `Class.cast`, unchanged (Effective Java, item 33)

**Practice on JDK 25.** To hold values of different types safely in one container, key it by `Class<T>` and read with `Class.cast`.

**Example.**

```java
import java.util.HashMap;
import java.util.Map;
import java.util.Objects;

final class Attributes {
    private final Map<Class<?>, Object> values = new HashMap<>();

    <T> void put(Class<T> type, T value) {
        values.put(Objects.requireNonNull(type), type.cast(value));
    }

    <T> T get(Class<T> type) {
        return type.cast(values.get(type));
    }
}
```

**Enforcement.** Judgement.

## `Function<T, Boolean>` is a `Predicate`: pick the specialised `java.util.function` type (Effective Java, item 44)

**Practice on JDK 25.** Reach for `java.util.function` first: `Predicate`, `UnaryOperator`, `BinaryOperator`, `Supplier`, and the primitive specialisations (`IntPredicate`, `ToLongFunction` and the rest). Write your own functional interface only for a named domain concept, for a checked exception the JDK types cannot throw, or for a contract worth documenting, and annotate it `@FunctionalInterface`. `Predicate.not` (11) makes a negated method reference read cleanly.

**Signals of a wrong choice.** `Function<T, Boolean>` is a `Predicate<T>`; `Function<T, T>` is a `UnaryOperator<T>`; `BiFunction<T, T, T>` is a `BinaryOperator<T>`; `Supplier<Void>` is a `Runnable`.

**Example.**

```java
import java.io.IOException;
import java.nio.file.Path;
import java.util.List;
import java.util.function.Predicate;

@FunctionalInterface
interface PathLoader {
    String load(Path path) throws IOException;   // a checked exception: no JDK type fits
}

final class Skus {
    private Skus() {}

    static List<String> nonBlank(List<String> skus) {
        return skus.stream().filter(Predicate.not(String::isBlank)).toList();
    }
}
```

**Enforcement.** `nonstandard-functional-type` (ast-grep: `Function<A, Boolean>`, `Function<A, A>`, `BiFunction<A, A, A>`, `BiFunction<A, A, Boolean>`, `Supplier<Void>`; suppress where `null` is a meaningful result or a library fixes the signature). Error Prone `LambdaFunctionalInterface`, `FunctionalInterfaceClash`, `FunctionalInterfaceMethodChanged`.
