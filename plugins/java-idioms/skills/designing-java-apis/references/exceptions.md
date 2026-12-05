# Exceptions in an API

Which exceptions a method throws, how it documents and words them, and what it leaves behind when it fails. Item numbers refer to Effective Java, 3rd edition.

## State tests and `Optional` instead of catch-driven logic (Effective Java, item 69)

**Practice on JDK 25.** Never use an exception to steer ordinary logic, such as ending a loop or choosing a branch. Offer a state-testing method or return an `Optional` instead.

**Enforcement.** PMD `ExceptionAsFlowControl` (a throw caught in the same `try`). The rest is judgement.

## The split between checked and unchecked is unchanged, and exception classes stay immutable (Effective Java, item 70)

**Practice on JDK 25.** Throw a checked exception when a careful caller can recover and should be made to think about it; throw a runtime exception for a broken precondition or other programming error. Do not subclass `Error`. Keep exception classes immutable.

**Enforcement.** Checkstyle `MutableException` (exception fields must be final), PMD `DoNotExtendJavaLangError`. Choosing between the two is judgement.

## Checked exceptions cost more with lambdas (Effective Java, item 71)

**Practice on JDK 25.** When the caller cannot do anything useful with a failure, throw an unchecked exception, or design the API with an `Optional` result or a state test. Checked exceptions do not pass through `Function`, `Supplier` and stream pipelines, so every lambda that calls such a method has to catch and wrap; that cost now falls on nearly all new code.

**Enforcement.** Error Prone `CheckedExceptionNotThrown` (declares a checked exception it cannot throw). PMD `SignatureDeclareThrowsException`. Checkstyle `IllegalThrows`.

## `Objects.checkIndex` and the `java.lang` exceptions cover most failures (Effective Java, item 72)

**Practice on JDK 25.** Reuse `IllegalArgumentException`, `IllegalStateException`, `NullPointerException`, `IndexOutOfBoundsException`, `UnsupportedOperationException`, `UncheckedIOException` and `NoSuchElementException` where they fit. Let `Objects.checkIndex` throw the index exception for you. Never throw bare `RuntimeException`, `Exception`, `Throwable` or `Error`.

**Enforcement.** PMD `AvoidThrowingRawExceptionTypes`, `AvoidThrowingNullPointerException`.

## Chain the cause when wrapping a lower-level exception (Effective Java, item 73)

**Practice on JDK 25.** Catch a lower-level exception that means nothing at your API's level and throw one that does, passing the original as the cause.

**Example.**

```java
import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;

final class TemplateStore {
    static final class TemplateNotFoundException extends Exception {
        TemplateNotFoundException(String name, Throwable cause) {
            super("template not found: " + name, cause);
        }
    }

    private final Path root;

    TemplateStore(Path root) { this.root = root; }

    String load(String name) throws TemplateNotFoundException {
        try {
            return Files.readString(root.resolve(name + ".tpl"));
        } catch (IOException e) {
            throw new TemplateNotFoundException(name, e);
        }
    }
}
```

**Enforcement.** Error Prone `UnusedException` (catches, then throws without the caught exception). PMD `PreserveStackTrace`, `AvoidRethrowingException`.

## `@throws` works in `///` comments; a `throws` clause lists only checked exceptions (Effective Java, item 74)

**Practice on JDK 25.** Write an `@throws` tag for every checked exception and for every unchecked one that is part of the contract. Declare only checked exceptions in the `throws` clause. `@throws` works in Markdown (`///`) comments too.

**Enforcement.** Error Prone `ThrowsUncheckedException` (an unchecked exception in a `throws` clause), `InvalidThrows`, `InvalidThrowsLink`.

## `Objects.checkIndex` and `formatted` put the failing values in the message (Effective Java, item 75)

**Practice on JDK 25.** Put the values that caused the failure in the message: the bad argument, the index and the bound, the state that was wrong. Prefer helpers that do it for you: `Objects.checkIndex`, and the `IndexOutOfBoundsException(int)` (9) and `(long)` (16) constructors, which include the index. `String.formatted` (15) builds longer messages. Helpful NullPointerException messages (14) already cover NPEs the JVM raises.

**Example.**

```java
final class Quota {
    private final int limit;
    private int used;

    Quota(int limit) { this.limit = limit; }

    void consume(int amount) {
        if (amount <= 0) {
            throw new IllegalArgumentException("amount must be positive: " + amount);
        }
        if (used + amount > limit) {
            throw new IllegalStateException(
                "quota exceeded: used %d + requested %d > limit %d".formatted(used, amount, limit));
        }
        used += amount;
    }
}
```

**Enforcement.** Judgement; no linter rule found. A `throw new IllegalArgumentException()` with no message is a prompt to add one.

## Flexible constructor bodies validate before `super(...)` (Effective Java, item 76)

**Practice on JDK 25.** Check everything before mutating anything, and prefer immutable types, which cannot be left half-changed. In constructors, flexible constructor bodies (JEP 513, final in 25) let a subclass reject bad arguments before the superclass constructor runs, instead of routing them through a static helper inside the `super(...)` call.

**Example.** Before JDK 25:

```java
class Count {
    final int value;

    Count(int value) { this.value = value; }
}

final class Positive extends Count {
    Positive(int n) { super(check(n)); }

    private static int check(int n) {
        if (n <= 0) throw new IllegalArgumentException("n must be positive: " + n);
        return n;
    }
}
```

On JDK 25:

```java
class Count {
    final int value;

    Count(int value) { this.value = value; }
}

final class Positive extends Count {
    Positive(int n) {
        if (n <= 0) throw new IllegalArgumentException("n must be positive: " + n);
        super(n);
    }
}
```

**Enforcement.** Judgement.

## `_` marks an unused exception, but an empty catch still needs a comment (Effective Java, item 77)

**Practice on JDK 25.** Never leave an empty catch block without a comment saying why ignoring the exception is correct. When the exception object is not used, name it `_` (JEP 456, final in 22) so readers and the compiler know it is deliberate. `_` alone does not justify an empty block. In tests, use `assertThrows` instead of a catch.

**Example.**

```java
import java.util.Optional;

final class Numbers {
    static Optional<Integer> parse(String text) {
        try {
            return Optional.of(Integer.parseInt(text));
        } catch (NumberFormatException _) {
            return Optional.empty();
        }
    }
}
```

**Enforcement.** `empty-catch` (ast-grep: an empty catch block, `_` included; a block holding only a comment does not match, and a parameter named `ignored` or `expected` is skipped). Measured on JDK 25: PMD `EmptyCatchBlock`, Checkstyle `EmptyCatchBlock` and Error Prone `EmptyCatch` all flag an empty catch named `_`. PMD exempts only parameters named `ignored` or `expected` (`allowExceptionNameRegex`); Checkstyle flags those too. Checkstyle `UnusedCatchParameterShouldBeUnnamed` fires on an unused `e` or `ignored` and not on `_`. Also Error Prone `CatchAndPrintStackTrace`, `InterruptedExceptionSwallowed`, `CatchingUnchecked`; PMD `AvoidPrintStackTrace`; Checkstyle `IllegalCatch`.
