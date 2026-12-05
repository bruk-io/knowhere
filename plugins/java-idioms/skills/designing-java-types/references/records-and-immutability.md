# Records, fields and immutable types

When a type should be a record, when it must not be, and how to keep a record actually immutable. Item numbers refer to Effective Java, 3rd edition.

## Records turn public fields into `x()` accessors, which bean-property consumers cannot see (Effective Java, item 16)

**Practice on JDK 25.** A public class never exposes a non-final instance field. For a transparent data carrier, declare a record: each component becomes a private final field with a public accessor named after it (`name()`, not `getName()`). Keep getters on classes that are not records. A public final field of an immutable type is still defensible in a package-private or nested type.

**Before converting a class to a record,** find every consumer that reads it by bean property name: templates, expression languages, `BeanUtils.copyProperties`, mappers configured for getters. On JDK 25 `java.beans.Introspector` reports no properties at all for a record, and the property names are strings, so the break shows at run time, not at compile time. An IDE conversion renames only the callers it can see.

An explicit accessor returns the stored state. Clamping or rewriting the value in the accessor breaks the rule that a record rebuilt from its accessors equals the original; do that work in the compact constructor.

**Example.** Avoid:

```java
public class Dimensions {
    public int width;
    public int height;
}
```

Prefer:

```java
public record Dimensions(int width, int height) {}
```

**Enforcement.** Checkstyle `VisibilityModifier` with `allowPublicFinalFields=false`, `protectedAllowed=false`, `packageAllowed=false` (silent on record components, fires on a public field of a class). PMD `DataClass` (a hint toward a record, or toward moving behaviour in). Error Prone `MutablePublicArray`, SpotBugs `MS_MUTABLE_ARRAY`.

## A record is only as immutable as its components, and a published type should not be a record (Effective Java, item 17)

**Practice on JDK 25.** Default to immutable types, and make a record the first choice for data you own. A record is final with final fields, but a mutable component stays mutable. Use immutable component types (`List.copyOf`, `Set.copyOf`, `Map.copyOf`, `java.time` types, other records, primitives), copy mutable inputs in the compact canonical constructor, and never return mutable internals from an explicit accessor.

**How the compact constructor works.** Assign to the parameter (`lines = List.copyOf(lines);`); the field assignment is appended after your code. Do not call the accessor inside the compact constructor: the fields are not assigned yet.

**Pitfalls.**
- `record Box(List<String> items)` is mutable through the list the caller passed in unless the constructor copies it. `List.copyOf` rejects null elements and returns an unmodifiable list; it does not copy the elements, so the element type must be immutable too.
- Array components: `equals`, `hashCode` and `toString` use the array's identity, and its contents stay mutable. Prefer an immutable collection. If an array is unavoidable, clone it in the constructor and in the accessor, and override `equals`, `hashCode` and `toString` with `Arrays.equals`, `Arrays.hashCode` and `Arrays.toString`.
- `Date`, `StringBuilder` and bean components: copy them, or replace them with `Instant` and other immutable types.
- How `copyOf` differs from a hand-written copy, and why a JPA entity's collections are never copied, belong to the designing-java-apis skill: see [method-signatures.md](../../designing-java-apis/references/method-signatures.md), item 50.

**When not to use a record.**
- A type a library publishes and must evolve. The components are the API: adding, removing or reordering one changes the canonical constructor and the accessors, and every record pattern that takes the type apart stops compiling. An extra constructor keeps old `new` calls working; nothing keeps old patterns working. Publish a final class with private fields and static factories, and keep records for types whose shape is the contract or that stay inside the module.
- A wide record. JDK 25 has no withers (derived record creation, JEP 468, is a candidate with no release), so construction and every copy with one change are positional, and two swapped arguments of the same type compile. Group related components into smaller records first; above about five components, add a builder that calls the canonical constructor (see [creating-instances.md](creating-instances.md), item 2).
- State that is not the API: a cached or lazily computed field, a representation that differs from what callers see, or identity (entities). A record cannot declare instance fields beyond its components; use a final class.

**Where a record is the recommended form.**
- Hibernate embeddables and composite keys: an `@Embeddable` record used through `@EmbeddedId` is the simplest id class and needs no no-argument constructor. Query projections can select straight into a record.
- Jackson request and response DTOs (record support since Jackson 2.12).
- Spring Boot `@ConfigurationProperties`: constructor binding works with a record and needs no `@ConstructorBinding` unless the record has more than one constructor.

**Value classes are not in JDK 25.** JEP 401 (value objects) is integrated as a preview in JDK 28 and is expected to still be preview in JDK 29. Write records now, add no `--enable-preview` and no `value` modifier. Value objects have no identity, so a cheap habit today is never to `synchronized` on a record and never to rely on `==` between records.

**Example.** Avoid (the caller keeps a handle on the list):

```java
import java.util.List;

record Order(String id, List<String> lines) {}
```

Prefer:

```java
import java.util.List;
import java.util.Objects;

record Order(String id, List<String> lines) {
    Order {
        Objects.requireNonNull(id);
        lines = List.copyOf(lines);   // unmodifiable copy; throws NullPointerException on a null element
    }
}
```

An array component, when one is unavoidable:

```java
import java.util.Arrays;

record Digest(byte[] bytes) {
    Digest {
        bytes = bytes.clone();
    }
    @Override public byte[] bytes() { return bytes.clone(); }
    @Override public boolean equals(Object o) {
        return o instanceof Digest d && Arrays.equals(bytes, d.bytes);
    }
    @Override public int hashCode() { return Arrays.hashCode(bytes); }
    @Override public String toString() { return "Digest" + Arrays.toString(bytes); }
}
```

Why a published type should not be a record. Version 1 of a library ships `public record Range(int lo, int hi) {}`, and a client writes:

```java
record Range(int lo, int hi) {}

final class Widths {
    static int width(Object o) {
        return o instanceof Range(int lo, int hi) ? hi - lo : 0;
    }
}
```

Version 2 adds a component and a two-argument constructor for old callers. Every `new Range(lo, hi)` still compiles; the pattern above fails with "incorrect number of nested patterns" (javac 25). Publish this instead:

```java
public final class Range {
    private final int lo;
    private final int hi;

    private Range(int lo, int hi) {
        if (lo > hi) throw new IllegalArgumentException("lo > hi: " + lo + " > " + hi);
        this.lo = lo;
        this.hi = hi;
    }

    public static Range of(int lo, int hi) { return new Range(lo, hi); }

    public int lo() { return lo; }
    public int hi() { return hi; }

    @Override public boolean equals(Object o) {
        return o instanceof Range r && lo == r.lo && hi == r.hi;
    }
    @Override public int hashCode() { return 31 * lo + hi; }
    @Override public String toString() { return "Range[" + lo + ", " + hi + "]"; }
}
```

**Enforcement.**
- `record-collection-component-no-copy` (ast-grep: a `List`, `Set`, `Map` or `Collection` component with no constructor that calls `copyOf` or `Collections.unmodifiable*`; suppress where the component already holds an immutable type).
- SpotBugs `EI_EXPOSE_REP` and `EI_EXPOSE_REP2` fire on a record with an uncopied `List` or array component and go quiet after `List.copyOf` in the compact constructor; an array cloned only in the constructor still gets `EI_EXPOSE_REP` from the generated accessor.
- Error Prone `ArrayRecordComponent` (fires on any array component, copied or not), `RecordAccessorInCompactConstructor`, `ImmutableEnumChecker`, and `Immutable`, which verifies only types annotated with Error Prone's own `@Immutable`. Unverified: whether `@Immutable` on a record checks its components.
- PMD `ImmutableField`. PMD `ArrayIsStoredDirectly` and `MethodReturnsInternalArray` never fire on record components.
- Whether a type should be a record at all, and whether it is published, is judgement.

## A record checks its own invariants in the compact constructor (Effective Java, item 49)

**Practice on JDK 25.** Put a record's invariants in its compact canonical constructor and throw when one is broken: `Objects.requireNonNull` for a missing component, `IllegalArgumentException` for a bad value, with a message that names the component and the value. Defaults go there too, assigned to the parameter. The invariant then holds wherever the record is built, in a test, a factory or a deserialiser, with nothing else having to run.

**Pitfalls.**
- Jakarta Bean Validation annotations (`@NotNull`, `@Size`, `@Pattern`) on record components check nothing on their own. They hold only where a validator runs, such as a Spring MVC argument marked `@Valid`, so the same record built anywhere else is unchecked. Keep them for a request DTO at a framework edge, if at all, and never in place of the constructor's checks.
- A check that reads anything outside the components (the clock, the environment, another service) is not an invariant. Leave it to the caller that has that context.
- Report every broken invariant of one record at once only when a person fixes them together, such as settings. Otherwise the first throw is enough.

**Example.**

```java
import java.net.URI;
import java.time.Duration;
import java.util.Objects;

record Target(URI address, Duration timeout) {
    Target {
        Objects.requireNonNull(address, "address");
        if (!address.isAbsolute() || address.getHost() == null) {
            throw new IllegalArgumentException("address is not absolute: " + address);
        }
        timeout = timeout == null ? Duration.ofSeconds(5) : timeout;
    }
}
```

**Enforcement.** None automatic: no check knows which values a record allows. Review it by hand.
