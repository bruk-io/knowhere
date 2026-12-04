# Collaborators and declared types

How a class gets the objects it works with, and which types its fields, parameters, returns and locals declare. Item numbers refer to Effective Java, 3rd edition.

## `Clock` and constructor parameters are the seams; stable values change nothing (Effective Java, item 5)

**Practice on JDK 25.** Pass collaborators (a clock, a repository, a `Supplier`, a client) through the constructor. Never build them with `new` inside the class or read them from statics. `java.time.Clock` is the standard seam for time. In a Spring application this is constructor injection, with the container owning scope. Stable values (JEP 502) are a preview API in 25 and change nothing here.

**Example.** Avoid:

```java
import java.time.Instant;

final class InvoiceService {
    private final InvoiceRepository repository = new InvoiceRepository();

    Invoice issue(String customer) {
        return repository.save(new Invoice(customer, Instant.now()));
    }
}

record Invoice(String customer, Instant issuedAt) {}

class InvoiceRepository {
    Invoice save(Invoice invoice) { return invoice; }
}
```

Prefer:

```java
import java.time.Clock;
import java.time.Instant;

final class InvoiceService {
    private final InvoiceRepository repository;
    private final Clock clock;

    InvoiceService(InvoiceRepository repository, Clock clock) {
        this.repository = repository;
        this.clock = clock;
    }

    Invoice issue(String customer) {
        return repository.save(new Invoice(customer, clock.instant()));
    }
}

record Invoice(String customer, Instant issuedAt) {}

interface InvoiceRepository {
    Invoice save(Invoice invoice);
}
```

**Enforcement.** `hardwired-dependency` (ast-grep: a non-static field initialised with `new`, skipping collections, builders, locks and atomics; suppress value objects). No existing linter rule covers this.

## Sequenced interfaces put encounter order in a signature; mapped collections keep Hibernate's types (Effective Java, item 64)

**Practice on JDK 25.** Declare fields, parameters and return types with interfaces (`List`, `Map`, `Set`, `Deque`, `Collection`). Where encounter order is part of a contract you own and index access is not needed, declare `SequencedCollection`, `SequencedSet` or `SequencedMap` (21) rather than `LinkedHashSet`, `LinkedHashMap`, or a plain `Collection` that hides the guarantee. Plain `Set` and `Map` stay right when order is not part of the contract. Locals, including when to use `var`, belong to the writing-java-method-bodies skill: see [locals-and-loops.md](../../writing-java-method-bodies/references/locals-and-loops.md).

**Why.** A concrete type in a signature makes every caller depend on it, so the implementation can no longer change. Before JDK 21, `Collection`, `Set` and `Map` could not say "has a defined order", which pushed APIs to declare `LinkedHashSet` or `LinkedHashMap`; the sequenced interfaces say it without naming an implementation.

**Framework exceptions.** On a field a framework maps or binds, such as a JPA entity collection or bound configuration, declare the collection type the framework documents (`Set`, `List`, `Map`, `Collection`). Hibernate requires its documented interface types on mapped collections.

**Example.** Avoid:

```java
import java.util.ArrayList;
import java.util.LinkedHashMap;

class Inventory {
    private final LinkedHashMap<String, Integer> counts = new LinkedHashMap<>();

    ArrayList<String> names() { return new ArrayList<>(counts.keySet()); }
}
```

Prefer:

```java
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.SequencedMap;

class Inventory {
    private final SequencedMap<String, Integer> byInsertion = new LinkedHashMap<>();

    List<String> names() { return List.copyOf(byInsertion.keySet()); }

    Map.Entry<String, Integer> newest() { return byInsertion.lastEntry(); }
}
```

**Enforcement.**
- PMD `LooseCoupling` reports concrete collection types on fields, parameters, returns and explicitly typed locals; add genuine concrete needs (`ArrayDeque`, `EnumMap`) to `allowedTypes`.
- Checkstyle `IllegalType` fires by default only on `HashMap`, `HashSet`, `LinkedHashMap`, `LinkedHashSet`, `TreeMap` and `TreeSet`; add `ArrayList` to `illegalClassNames` to catch it.
- Error Prone `NonApiType` (on by default) flags an `ArrayList` parameter, not fields.
- Whether order is part of the contract is judgement.
