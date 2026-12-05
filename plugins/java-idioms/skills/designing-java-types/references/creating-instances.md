# Creating instances: factories, builders, singletons, utility classes

How a type lets callers make one, or stops them. Item numbers refer to Effective Java, 3rd edition.

## A static factory on a record cannot hide its canonical constructor (Effective Java, item 1)

**Practice on JDK 25.** Add a static factory when you need a name, caching, a subtype as the result, or validation shared between overloads. `List.of`, `Set.of`, `Map.of`, `Map.entry` and `copyOf` are the JDK's own form of the idiom. Private interface methods (Java 9) let a factory on an interface share helpers.

**Records.** A record's canonical constructor cannot be less accessible than the record itself (`record R(int x) { private R {} }` fails: "attempting to assign stronger access privileges"). A factory on a record is a convenience; it does not stop `new`. Where construction must be controlled (caching, instance control, hiding the implementation), use a final class with a private constructor, or return an interface type, ideally sealed.

**Example.**

```java
import java.util.Objects;

public record Money(long minor, String currency) {
    public Money {
        Objects.requireNonNull(currency);
        if (currency.length() != 3) throw new IllegalArgumentException("currency: " + currency);
    }

    public static Money ofMajor(long major, String currency) {
        return new Money(Math.multiplyExact(major, 100), currency);
    }
}
```

**Enforcement.** Judgement; no checker flags a constructor that should be a factory.

## JDK 25 has no withers or named arguments, so a wide record gets a builder (Effective Java, item 2)

**Practice on JDK 25.** For plain data, a record with a compact constructor does the validation and the copying. Its canonical constructor's positional parameters are its only construction API, and JDK 25 has no named arguments, default arguments or withers (JEP 468 is not in 25). Once a record has more than about five components, or several optional ones, add a builder. Do not write a telescoping set of constructors.

**How.** A static nested builder with a private constructor, and a `build()` that calls the canonical constructor, so there is one validation path. Lombok `@Builder` on the record generates the same shape.

**Example.**

```java
import java.util.ArrayList;
import java.util.List;
import java.util.Objects;

public record Request(String url, String method, int timeoutMs, List<String> headers) {
    public Request {
        Objects.requireNonNull(url);
        method = method == null ? "GET" : method;
        headers = List.copyOf(headers);
    }

    public static Builder builder(String url) { return new Builder(url); }

    public static final class Builder {
        private final String url;
        private String method;
        private int timeoutMs = 30_000;
        private final List<String> headers = new ArrayList<>();

        private Builder(String url) { this.url = url; }

        public Builder method(String method) { this.method = method; return this; }
        public Builder timeoutMs(int timeoutMs) { this.timeoutMs = timeoutMs; return this; }
        public Builder header(String header) { headers.add(header); return this; }

        public Request build() { return new Request(url, method, timeoutMs, headers); }
    }
}
```

**Enforcement.** PMD `ExcessiveParameterList`, Checkstyle `ParameterNumber` and `RecordComponentNumber`. Their thresholds are configuration, not a rule this plugin sets. Suppress on generated or serialisation-bound code.

## The DI container owns singleton scope; an enum serves code with no container (Effective Java, item 3)

**Practice on JDK 25.** In application code, do not write singletons: register the class with the DI container in singleton scope and inject it, so its lifecycle is configuration rather than a static. A container does not create enum beans, so in a Spring application the container-managed bean is the answer and the enum is for code with no container. Where a real process-wide singleton is needed, use a single-element enum (stateless services, strategies) or a private constructor with a holder class (when it must extend a class or be built lazily). Never keep mutable state in a static singleton that tests cannot replace.

**Lazy holders.** How to build a holder class or a double-checked field safely, including what its initialiser must not do on virtual threads, belongs to the writing-concurrent-java skill: see [lazy-initialisation.md](../../writing-concurrent-java/references/lazy-initialisation.md), item 83.

**Example.** Avoid:

```java
import java.util.HashMap;
import java.util.Map;

final class Settings {
    static Settings instance = new Settings();
    final Map<String, String> values = new HashMap<>();
    private Settings() {}
}
```

Prefer, where a static is really needed:

```java
import java.time.Instant;
import java.util.function.Supplier;

enum SystemClock implements Supplier<Instant> {
    INSTANCE;

    @Override public Instant get() { return Instant.now(); }
}
```

Prefer, in application code (the container owns the scope):

```java
import java.time.Clock;

final class Checkout {
    private final Clock clock;

    Checkout(Clock clock) { this.clock = clock; }
}
```

**Enforcement.** `mutable-static-singleton` (ast-grep: a non-final static field typed as its own class in a class with a private constructor; an enum with mutable state is not covered). PMD `NonThreadSafeSingleton`. Error Prone `StaticAssignmentInConstructor` (the `instance = this` pattern), `ClassInitializationDeadlock`, `MutablePublicArray`. SpotBugs `MS_SHOULD_BE_FINAL`, `MS_MUTABLE_COLLECTION`, `MS_EXPOSE_REP`.

## A static-helper class is `final` with a private constructor, never abstract (Effective Java, item 4)

**Practice on JDK 25.** A class of static helpers is `final` with one private constructor; throwing `AssertionError` from it is optional. Never make it abstract to stop instantiation: that invites subclassing and still allows a subclass instance.

**Example.**

```java
public final class Checksums {
    private Checksums() {}

    public static int adler32(byte[] data) {
        var checksum = new java.util.zip.Adler32();
        checksum.update(data);
        return (int) checksum.getValue();
    }
}
```

**Enforcement.** Error Prone `PrivateConstructorForUtilityClass` is off by default; enable it with `-Xep:PrivateConstructorForUtilityClass:WARN`. PMD `InstantiableUtilityClass` (formerly `UseUtilityClass`) and `ClassWithOnlyPrivateConstructorsShouldBeFinal`. Checkstyle `HideUtilityClassConstructor`. javac `-Xlint:missing-explicit-ctor` warns on a public class with an implicit default constructor in an exported package, so only in named modules. Suppress on classes a framework or annotation processor instantiates.
