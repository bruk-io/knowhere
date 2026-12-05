# Inheritance, final and sealed classes, interfaces

Who may extend a type, and how to build families of types. Item numbers refer to Effective Java, 3rd edition.

## An override of a JDK class misses every path that bypasses it (Effective Java, item 18)

**Practice on JDK 25.** Do not extend a concrete class you do not control, the JDK collections above all; hold an instance and forward to it. Make your own classes `final` or `sealed` unless they are documented for extension. Where you do extend, a constructor that calls an overridable method is still a trap.

**Why.** An override only holds if every path into the parent goes through the overridden method, and the parent never promised that. Run on JDK 25: a `HashMap<String, V>` subclass that lower-cases keys in an overridden `put` and `get` stores `"Beta"` unchanged through `putAll` and `"Gamma"` unchanged through `computeIfAbsent`, because neither calls `put`. Afterwards `get("beta")` and `get("gamma")` both return `null`, and `keySet()` is `[Gamma, alpha, Beta]`.

**What JDK 25 adds.** Flexible constructor bodies (JEP 513, final in 25) let a subclass validate its arguments before `super(...)`. javac `-Xlint:this-escape` (21) warns when a constructor can hand `this` to a method a subclass overrides.

**Example.** Avoid:

```java
import java.util.HashMap;
import java.util.Locale;

class KeyCache<V> extends HashMap<String, V> {
    @Override public V put(String key, V value) {
        return super.put(key.toLowerCase(Locale.ROOT), value);
    }

    @Override public V get(Object key) {
        return super.get(((String) key).toLowerCase(Locale.ROOT));
    }
    // putAll, computeIfAbsent, merge and putIfAbsent bypass put: keys keep their case
}
```

Prefer (every way in goes through one method you own):

```java
import java.util.HashMap;
import java.util.Locale;
import java.util.Map;
import java.util.Optional;
import java.util.function.Function;

final class KeyCache<V> {
    private final Map<String, V> entries = new HashMap<>();

    private static String normalise(String key) { return key.toLowerCase(Locale.ROOT); }

    void put(String key, V value) { entries.put(normalise(key), value); }

    void putAll(Map<String, ? extends V> more) { more.forEach(this::put); }

    V computeIfAbsent(String key, Function<String, ? extends V> loader) {
        return entries.computeIfAbsent(normalise(key), loader);
    }

    Optional<V> get(String key) { return Optional.ofNullable(entries.get(normalise(key))); }
}
```

**Enforcement.** `extends-jdk-collection` (ast-grep: `extends` of `ArrayList`, `HashMap`, `TreeSet`, `Vector`, `Stack`, `Hashtable` and the like; suppress a deliberate subclass that overrides no mutator). javac `-Xlint:this-escape`. Checkstyle `DesignForExtension` (strict by default) and `FinalClass`. PMD `ClassWithOnlyPrivateConstructorsShouldBeFinal`.

## `final` or `sealed` unless documented for extension, except the classes Spring and JPA subclass (Effective Java, item 19)

**Practice on JDK 25.** Every class is one of: `final`; `sealed` with an explicit `permits` list, when you own the subtypes and they live in the same module; deliberately designed and documented for extension; or left open because a framework subclasses it at run time. An open class documents its self-use of overridable methods and calls no overridable method from a constructor.

**Framework exceptions.** Leave these classes non-final, and leave their public methods non-final too, with a one-line comment naming the framework that subclasses them:
- Spring beans that are proxied: `@Configuration` classes (bean methods are intercepted), and any bean that carries or contains `@Transactional`, `@Cacheable`, `@Async`, `@Validated`, or an aspect's pointcut. Spring Boot uses CGLIB class proxies by default. A `final` class fails at startup. A `final` method is worse: it is silently not advised, so the transaction or the cache simply does not happen.
- JPA `@Entity` and `@MappedSuperclass` classes. Jakarta Persistence allows no final entity class and no final methods or persistent fields on it, and Hibernate subclasses entities for lazy proxies.
- Classes mocked on a Mockito setup that cannot mock finals (Mockito before 5, or the subclass mock maker). Mockito 5's default inline mock maker mocks final classes, so upgrading removes this reason.

Adding `final` is never an automatic fix. The code compiles, then fails at startup or loses behaviour at run time. Treat a missing `final` as a prompt to decide.

**Sealed types.** Each permitted subtype is exactly one of `final`, `sealed` or `non-sealed`; records are implicitly final. Permitted subtypes must be in the same named module, or the same package in the unnamed module. `permits` may be left out only when every subtype is in the same file; write it anyway so readers need not scan the file. Use sealed when the set of variants is a domain fact you own that changes rarely (AST nodes, results, events, states, protocol messages) and callers should be able to handle every variant. Do not seal an extension point third parties implement, or a hierarchy that grows across module boundaries.

**Pitfalls.**
- Adding a permitted subtype breaks every exhaustive switch over the type at compile time, and a switch compiled against the old version throws `MatchException` when it meets the new subtype. Inside one build that is the point; in a published API it is a breaking change.
- `non-sealed` quietly reopens that branch: exhaustiveness still compiles, but the branch can hold subtypes nobody listed.

**Example.** Avoid (open by accident; a subclass can break the invariant):

```java
public class Money {
    protected long cents;

    public Money(long cents) { this.cents = cents; }
}
```

Prefer:

```java
public final class Money {
    private final long cents;

    public Money(long cents) { this.cents = cents; }
}
```

```java
public sealed interface Payment permits Card, Transfer, Cash {}

record Card(String last4) implements Payment {}
record Transfer(String iban) implements Payment {}
record Cash() implements Payment {}
```

Keep open, because Spring subclasses the bean to apply the transaction:

```java
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
public class RefundService {
    @Transactional
    public void refund(String paymentId) {
        // not final: a final method is never advised, so it would run without a transaction
    }
}
```

**Enforcement.**
- `class-not-final-or-sealed` (ast-grep hint: a public class that is not `final`, `sealed`, `non-sealed` or `abstract`, skipping classes with JPA or Spring stereotype annotations and classes with `@Transactional`, `@Cacheable`, `@CachePut`, `@CacheEvict` or `@Async` methods). Report it as a decision, never as an error, never with an automatic fix. Add a project's own proxying annotations (a custom stereotype, `@Retryable`) to the rule's list.
- `final-on-proxied-type` (ast-grep: the opposite mistake, `final` on a class or method that Spring proxies or JPA subclasses). It ships as a warning, but fix every hit rather than suppress it: the code compiles and then fails at startup or silently loses its advice.
- javac `-Xlint:this-escape` is the mechanical check for overridable calls from constructors: on javac 25 it warns on a public non-final class whose public constructor calls a protected method, and stays silent when the class is `final` or package-private. PMD `ConstructorCallsOverridableMethod` covers the same hazard.
- Checkstyle `SealedShouldHavePermitsList`, `FinalClass` (only private-constructor classes), `DesignForExtension` (noisy; for libraries). PMD `ClassWithOnlyPrivateConstructorsShouldBeFinal`. Error Prone has no "class should be final" rule. Unverified: how Checkstyle `DesignForExtension` and `FinalClass` treat sealed classes.

## Records and enums share a type only through an interface, so a sealed interface roots the family (Effective Java, item 20)

**Practice on JDK 25.** Define a type with an interface. For a closed set of variants, use a sealed interface implemented by records and enums: records and enums cannot extend a class, so an interface is the only way to give them a shared type. Use an abstract class only when an open family needs shared mutable state or invariants its constructor enforces.

**Example.** Avoid:

```java
abstract class Event {
    abstract String describe();
}

final class Login extends Event {
    @Override String describe() { return "login"; }
}
```

Prefer:

```java
sealed interface Event permits Login, Logout {
    default String describe() {
        return switch (this) {
            case Login l -> "login " + l.user();
            case Logout l -> "logout " + l.user();
        };
    }
}

record Login(String user) implements Event {}
record Logout(String user) implements Event {}
```

**Enforcement.** `stateless-abstract-class` (ast-grep: an abstract class with no fields, no constructor, no superclass and no protected helpers; suppress where a framework requires a class, such as JAX-RS or Android base classes). PMD `AbstractClassWithoutAbstractMethod`, `AbstractClassWithoutAnyMethod`, `EmptyMethodInAbstractClassShouldBeAbstract`.

## A new `default` method lands in every existing implementation; private interface methods share its code (Effective Java, item 21)

**Practice on JDK 25.** Add a `default` method to a published interface only after working through what it does in every existing implementation. Share code between default methods with private interface methods (Java 9). Seal an interface you do not want others to implement. Keep state in an abstract skeletal class, not the interface.

**Why.** Sequenced collections (JEP 431, JDK 21) are the case study: adding `reversed()` high in the collection hierarchy needed covariant overrides on `List` and `Deque` that are source and binary incompatible with a class implementing both, and the JEP warns that obvious names such as `reversed()` and `getFirst()` risk clashing with methods third-party classes already had.

**Example.**

```java
sealed interface Event permits Created, Deleted {
    String id();

    default String describe() { return prefix() + id(); }

    private String prefix() { return getClass().getSimpleName() + ":"; }
}

record Created(String id) implements Event {}
record Deleted(String id) implements Event {}
```

**Enforcement.** Judgement. javac `-Xlint:overrides` covers part of the override-clash space.

## A constant lives in the class or enum that owns it (Effective Java, item 22)

**Practice on JDK 25.** No interface that exists to hold constants. Put a constant in the class that owns it, in an enum, or in a final utility class.

**Enforcement.** Checkstyle `InterfaceIsType` (allows marker interfaces by default; its docs cite an older item number). PMD `ConstantsInInterface`. Error Prone `InterfaceWithOnlyStatics`.
