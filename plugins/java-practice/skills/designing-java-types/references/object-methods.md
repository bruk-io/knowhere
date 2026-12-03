# Equality, hashing, string form, copying and ordering

The methods every Java object carries, and when a JDK 25 codebase writes them by hand. Item numbers refer to Effective Java, 3rd edition.

## Records generate a correct `equals`; entities and identity types still need one by hand (Effective Java, item 10)

**Practice on JDK 25.** Do not write `equals` for a type that is only its data: declare a record. The generated `equals` is true when the argument is the same record class and every component matches (references through `Objects.equals`, primitives through the wrapper's `compare`), so it already meets the `Object.equals` contract. Write `equals` by hand only for a type with identity or with an equivalence that is not component-by-component, and then use a pattern `instanceof`, not `getClass()`.

**Why.** Records (final in 16) remove the hand-written method and the bugs that come with it. A record is final and cannot extend a class, so the old problem of keeping `equals` symmetric across a class hierarchy does not arise; for a closed family use a sealed interface implemented by records. The record's algorithm is unspecified (component order, which methods it calls), so never depend on side effects or comparison order inside component `equals` methods.

**Still written by hand:**
- JPA entities. A record cannot be an entity (Jakarta Persistence 3.2: an entity is a non-final class with non-final persistent fields). Base `equals` and `hashCode` on an immutable natural key backed by a unique constraint. If the entity has only a database-generated id, `equals` compares ids only when both are non-null, and `hashCode` returns a constant such as `Shipment.class.hashCode()`: the id is assigned at persist, so a hash over it strands the entity in the wrong bucket of any `HashSet` that held it before. Use `instanceof` and read the other side's key through its getter, because Hibernate can pass a lazy proxy whose fields are not populated; for the same reason the constant must not come from `getClass()`, which returns the proxy class. Records are allowed as embeddables and primary-key classes.
- Classes in a non-final hierarchy.
- Records with an array component, or a component whose own `equals` is wrong for this type (see [records-and-immutability.md](records-and-immutability.md)).
- Records that need a looser equivalence and must keep the caller's original form. If the original form need not be kept, normalise in the compact constructor instead (next section).

**Example.** Avoid:

```java
import java.util.Objects;

final class Money {
    private final long cents;
    private final String currency;

    Money(long cents, String currency) {
        this.cents = cents;
        this.currency = Objects.requireNonNull(currency);
    }

    long getCents() { return cents; }
    String getCurrency() { return currency; }

    @Override public boolean equals(Object o) {
        return o instanceof Money m && cents == m.cents && currency.equals(m.currency);
    }
    @Override public int hashCode() { return Objects.hash(cents, currency); }
    @Override public String toString() { return "Money[" + cents + " " + currency + "]"; }
}
```

Prefer:

```java
import java.util.Objects;

record Money(long cents, String currency) {
    Money {
        Objects.requireNonNull(currency);
    }
}
```

An entity with only a generated id (mapping annotations other than `@Entity` omitted):

```java
import jakarta.persistence.Entity;

@Entity
public class Shipment {   // not final: JPA and Hibernate proxies subclass it
    private Long id;      // assigned by the database on persist

    public Long getId() { return id; }

    @Override public boolean equals(Object o) {
        return this == o
            || o instanceof Shipment other && id != null && id.equals(other.getId());
    }

    @Override public int hashCode() {
        return Shipment.class.hashCode();   // same before and after persist, same for proxies
    }
}
```

**Enforcement.** `final-on-proxied-type` (ast-grep: `final` on an entity class or its methods, which JPA forbids). `class-with-equals-maybe-record` (ast-grep, hint: a class with hand-written `equals` and only final fields may want to be a record; skip entities, Jackson-bound classes and classes that must stay open). Error Prone `EqualsGetClass`, `EqualsUnsafeCast`, `EqualsIncompatibleType`, `EqualsReference`, `EqualsWrongThing`, `EqualsNull`, `ArrayEquals`. PMD `CompareObjectsWithEquals`. Whether the equivalence is the right one is judgement.

## A record that overrides `equals` must override `hashCode`, or normalise instead (Effective Java, item 11)

**Practice on JDK 25.** On a record, do nothing: the generated `hashCode` agrees with the generated `equals`. If you override `equals` on any class, a record included, override `hashCode` in the same change over exactly the fields `equals` uses. To give a record a looser equivalence, normalise the component in the compact constructor so the generated pair stays correct; override both only when the caller's original form must be kept. Do not rely on a record's hash value being the same across JVM runs; its algorithm is unspecified.

**Why.** A record that overrides only `equals` keeps the generated `hashCode`, which hashes the raw components and disagrees with the looser `equals`. Error Prone, SpotBugs and javac do not report this on a record.

**Example.** Avoid (equal values hash differently):

```java
import java.nio.file.Path;

record ResourcePath(Path value) {
    @Override public boolean equals(Object o) {
        return o instanceof ResourcePath p && value.normalize().equals(p.value.normalize());
    }
    // "conf/./app.yml" and "conf/app.yml" are equal but hash differently
}
```

Prefer one canonical form:

```java
import java.nio.file.Path;

record ResourcePath(Path value) {
    ResourcePath {
        value = value.normalize();
    }
}
```

When the caller's spelling must be kept, override both over the same normalised form:

```java
import java.nio.file.Path;

record ResourcePath(Path value) {
    @Override public boolean equals(Object o) {
        return o instanceof ResourcePath p && value.normalize().equals(p.value.normalize());
    }
    @Override public int hashCode() {
        return value.normalize().hashCode();
    }
}
```

**Enforcement.** PMD `OverrideBothEqualsAndHashcode` or Checkstyle `EqualsHashCode`: both fire on a record that overrides only `equals`, so keep one of them on even where Error Prone runs. Error Prone `EqualsHashCode`, SpotBugs `HE_EQUALS_NO_HASHCODE` and javac `-Xlint:overrides` miss records. Error Prone `InconsistentHashCode` (hash uses fields `equals` ignores) and `ArrayHashCode`.

## A record's generated `toString` prints every component, secrets included (Effective Java, item 12)

**Practice on JDK 25.** A record's generated `toString` is enough for diagnostics. Write `toString` by hand for any type, records included, that holds a secret or personal data, or whose useful description differs from its components. Never parse a `toString` result.

**Why.** The generated string carries the class name and every component name and value, so a record with a password, token or personal-data component leaks it into every log line that prints the record. Its format is unspecified and may change between releases.

**Example.** Avoid (prints the password):

```java
record Login(String user, String password) {}
```

Prefer:

```java
record Login(String user, String password) {
    @Override public String toString() {
        return "Login[user=" + user + ", password=***]";
    }
}
```

**Enforcement.** `record-secret-component-without-tostring` (ast-grep: a record component whose name ends in a secret word, and no `toString`; narrow the name list where `token` means a parser token). Error Prone `ObjectToString`, `ArrayToString`, `ToStringReturnsNull`, `OverrideThrowableToString` (override `getMessage()` on throwables instead). Personal data under ordinary names is judgement.

## Copy constructors and `copyOf` factories in new code; `clone()` only for arrays (Effective Java, item 13)

**Practice on JDK 25.** Do not implement `Cloneable` in new code. Offer a copy constructor or a static `copyOf` factory. A record whose components are immutable needs no copy at all. `array.clone()` remains the right way to copy an array.

**Exceptions.** A legacy type that callers already clone stays `Cloneable`.

**Example.**

```java
final class Polynomial {
    private final int[] coefficients;

    Polynomial(int[] coefficients) { this.coefficients = coefficients.clone(); }

    Polynomial(Polynomial other) { this(other.coefficients); }   // copy constructor
}
```

**Enforcement.** `implements-cloneable` (ast-grep: any `implements Cloneable`). The existing rules police how a clone is written, not whether to write one: PMD `ProperCloneImplementation`, `CloneMethodMustImplementCloneable`, `CloneMethodMustBePublic`, `CloneMethodReturnTypeMustMatchClassName`; SpotBugs `CN_IDIOM`, `CN_IDIOM_NO_SUPER_CALL`, `CN_IMPLEMENTS_CLONE_BUT_NOT_CLONEABLE`; Checkstyle `NoClone`, `SuperClone`.

## `compareTo` built from a `Comparator` chain, because subtraction overflows (Effective Java, item 14)

**Practice on JDK 25.** Implement `Comparable<T>` on a type with a natural order. Build `compareTo` from a static `Comparator.comparing(...).thenComparing(...)` chain, or `Integer.compare` and its siblings, never subtraction. A record is a good host: its components are the sort keys.

**Why.** Subtraction overflows: with `return age - other.age;`, comparing an age of `Integer.MIN_VALUE` with an age of `1` returns `2147483647`, a positive number (run on JDK 25).

**Example.**

```java
import java.util.Comparator;

record Person(String last, String first, int age) implements Comparable<Person> {
    private static final Comparator<Person> ORDER =
        Comparator.comparing(Person::last)
                  .thenComparing(Person::first)
                  .thenComparingInt(Person::age);

    @Override public int compareTo(Person other) { return ORDER.compare(this, other); }
}
```

**Enforcement.** `compareto-subtraction` (ast-grep: `return a - b;` inside `compareTo`; suppress where the operands are `char` or `byte`). Error Prone `ComparableType`, `ComparisonContractViolated`, `CompareToZero`, `ComparableAndComparator`. SpotBugs `EQ_COMPARETO_USE_OBJECT_EQUALS`, `CO_COMPARETO_INCORRECT_FLOATING`, `CO_COMPARETO_RESULTS_MIN_VALUE`, `RV_NEGATING_RESULT_OF_COMPARETO`.
