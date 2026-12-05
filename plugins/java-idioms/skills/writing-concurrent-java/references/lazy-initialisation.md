# Lazy values on JDK 25: the holder class and the volatile local still hold

Item 83 on JDK 25. The classic idioms are all still correct, and nothing final in 25 replaces them.

## Practice

- Initialise eagerly (a `final` field set in the constructor or a static initialiser) unless a measurement shows the cost matters. Laziness adds a race to reason about and moves a failure from start-up to first use.
- Do not hand-roll singletons in application code; let the DI container own scope. Where a process-wide stateless instance is needed, an enum works.
- A lazy static value: the holder-class idiom. The JVM initialises the nested class on first use, once, with the necessary synchronisation, and later reads take no lock.
- A lazy instance value: a `volatile` field with double-checked locking that reads the field into a local once and publishes only a fully built object. If contention does not matter, a plain `synchronized` accessor is simpler.
- Never double-check a field that is not `volatile`: another thread can see the reference before the object's fields.
- Build the object in a local and assign it last. Even with `volatile`, a thread can see a partly initialised object if state changes after the assignment.
- A holder's static initialiser must not block (network, file or waiting on another thread): on JDK 25 a virtual thread blocking inside `<clinit>` pins its carrier (see [pinning.md](pinning.md)). If building the value blocks, use the volatile form.
- JEP 491 (JDK 24) means `synchronized` lazy init no longer pins, which removes the old virtual-thread argument against the volatile form. Building the value under the lock is the one exception to keeping locks to the state change: every caller needs that value and would wait for it anyway.

## `StableValue` is preview in 25, and renamed `LazyConstant` in 26

`StableValue` (JEP 502) is preview in 25 and needs `--enable-preview`. It became `LazyConstant` (JEP 526, second preview, JDK 26), with a factory-based API, the lazy list and map factories moved to `List` and `Map`, and `null` no longer allowed as a computed value; it is still preview in 27 and in the version targeted to 28. Do not recommend either on 25.

## Example

```java
// avoid: double-checked locking on a field that is not volatile
final class RegistryOld {
    private static RegistryOld instance;
    static RegistryOld get() {
        if (instance == null) {
            synchronized (RegistryOld.class) {
                if (instance == null) instance = new RegistryOld();
            }
        }
        return instance;
    }
}

// prefer: holder class for a static value
final class Registry {
    private Registry() {}

    private static final class Holder {
        static final Registry INSTANCE = new Registry();   // must not block
    }

    static Registry get() { return Holder.INSTANCE; }
}

// prefer: volatile field read into a local, for an instance value
final class Report {
    private volatile Template template;

    Template template() {
        Template t = template;
        if (t == null) {
            synchronized (this) {
                t = template;
                if (t == null) template = t = Template.load();
            }
        }
        return t;
    }

    record Template(String body) {
        static Template load() { return new Template("..."); }
    }
}
```

## Enforcement

- `blocking-in-static-initialiser` (heuristic hint): known blocking calls in a holder's static initialiser.
- `lazy-getter-nonvolatile`: `if (f == null) f = ...` on a field that is neither `volatile` nor `final`, outside any `synchronized` method or block. It still reports a field guarded by a lock the caller holds.
- Error Prone `DoubleCheckedLocking` (on by default) and SpotBugs `DC_DOUBLECHECK` flag double-checked locking on a non-volatile field only. SpotBugs `DC_PARTIALLY_CONSTRUCTED` fires when state changes after the assignment.
- PMD `DoubleCheckedLocking` ignores `volatile` fields and is safe to enable. PMD `NonThreadSafeSingleton` approximates the unsynchronised lazy getter and fires on thread-confined code too. Leave PMD `AvoidUsingVolatile` and `AvoidSynchronizedStatement` off: both fire on the correct volatile form.
- Judgement: whether laziness is justified at all.
