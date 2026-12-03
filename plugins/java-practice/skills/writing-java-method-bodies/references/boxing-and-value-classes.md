# Boxing, value-based classes and Valhalla readiness

Items 61 and 6 (the boxing and caching parts).

## Primitives over boxes (item 61)

Use `int`, `long`, `double` and `boolean` for locals, fields, parameters and returns unless null is a real state or a generic type argument forces a box. Compare boxed values with `equals` or `Objects.equals`. Unbox explicitly before arithmetic. Use `IntStream`, `LongStream` and `OptionalInt` instead of `Stream<Integer>` and `Optional<Integer>` for numeric pipelines. A `List<Integer>` still boxes on JDK 25 (generics over primitives were not delivered).

On JDK 25, `Integer.valueOf` guarantees caching only for -128 to 127, so `==` on boxes is true for 127 and false for 128 (run on 25). Under JEP 401 value objects, `==` on an `Integer` becomes a value comparison, so code that relied on either behaviour changes silently.

```java
import java.util.HashMap;
import java.util.Map;
import java.util.Objects;

class Boxing {
    // avoid: identity comparison of boxes
    static boolean sameOld(Integer a, Integer b) {
        return a == b;
    }

    // avoid: unboxing null throws on the first new word
    static Map<String, Integer> tallyOld(Iterable<String> words) {
        Map<String, Integer> counts = new HashMap<>();
        for (String word : words) {
            Integer seen = counts.get(word);
            counts.put(word, seen + 1);
        }
        return counts;
    }

    // prefer
    static boolean same(Integer a, Integer b) {
        return Objects.equals(a, b);
    }

    static Map<String, Integer> tally(Iterable<String> words) {
        Map<String, Integer> counts = new HashMap<>();   // a type argument must box
        for (String word : words) {
            int seen = counts.getOrDefault(word, 0);
            counts.put(word, seen + 1);
        }
        return counts;
    }
}
```

A nullable box is legitimate: an "unset" optional DTO field, a nullable database column. JPA and Hibernate entities need wrappers for nullable columns and for generated ids, which are null until persisted. Keep them; do not turn every `Integer` field into `int`.

Enforcement:
- Error Prone `BoxedPrimitiveEquality` (error), `UnnecessaryBoxedVariable`, `ReferenceEquality`; SpotBugs `RC_REF_COMPARISON` and `NP_BOOLEAN_RETURN_NULL`; PMD `CompareObjectsWithEquals`.
- `boxed-field`, a heuristic for an unannotated boxed field. It skips annotated fields and the fields of `@Entity`, `@Embeddable` and `@MappedSuperclass` classes. A nullable field it matches is a suppression, not a defect.
- `boxed-accumulator`, a boxed local that a later statement compound-assigns.

## Never construct wrappers (item 6)

Use autoboxing or `valueOf`; keep accumulators and loop variables primitive. `new Integer(5)` was deprecated in 9, deprecated for removal in 16, and on JDK 25 is plain deprecated again (no removal planned). It still allocates every time. Do not rely on the small-value cache, and do not use identity to detect "same" boxed values. The JIT often removes short-lived boxes, but do not write code that depends on it; measure.

```java
class Accumulate {
    // avoid: a box per iteration, then unboxed again
    static double sumOld(int n) {
        double total = 0;
        for (int i = 0; i < n; i++) {
            Double d = Double.valueOf(i);
            total += d;
        }
        return total;
    }

    // prefer
    static double sum(int n) {
        double total = 0;
        for (int i = 0; i < n; i++) {
            total += i;
        }
        return total;
    }
}
```

Enforcement: `wrapper-constructor`; javac `-Xlint:deprecation`; Error Prone `BoxedPrimitiveConstructor`; PMD `PrimitiveWrapperInstantiation` and `UnnecessaryBoxing`; SpotBugs `DM_NUMBER_CTOR` and the `BX_` family. `list.remove(Integer.valueOf(i))` is intentional boxing to pick the right overload; keep it and suppress.

## Value-based classes and Valhalla readiness

The wrapper classes and many `java.time` types, `Optional` and others are value-based (JEP 390, JDK 16): their identity is meaningless. JEP 401 (value objects) is preview and integrated for JDK 28, due in March 2027. It needs `--enable-preview` at compile and run time and is not usable by default on JDK 25. Write code now that survives it. Under it, `Integer`, `LocalDate`, `Optional` and about 30 other `java.*` classes become value classes; `synchronized` on one throws at run time, and weak references to one throw.

Checklist for JDK 25 code:
1. No `==` or `!=` between boxed values or value-based instances (`Optional`, `LocalDate`, `Duration`). Use `equals`.
2. No `synchronized`, `wait` or `notify` on them, including through an `Object`-typed field. Lock a private `final Object`; that is safe for virtual threads since JDK 24 (JEP 491).
3. No `IdentityHashMap`, `WeakHashMap`, `WeakReference`, `Cleaner.register` or `System.identityHashCode` on them.
4. No wrapper constructors.
5. Do not depend on cache behaviour.
6. A class of your own that should be a value class: make it final and immutable with state-based `equals`, and do not lock on it. Mark nothing yet.

```java
class Locking {
    // avoid: a shared, value-based lock
    private final Integer lockOld = 0;
    void workOld() {
        synchronized (lockOld) { /* ... */ }
    }

    // prefer
    private final Object lock = new Object();
    void work() {
        synchronized (lock) { /* ... */ }
    }
}
```

Enforcement: javac `-Xlint:identity` (on 25; `synchronization` is a deprecated alias) warns on locking and, since 25, on weak references to value-based classes. Error Prone `LockOnBoxedPrimitive`, `IdentityHashMapBoxing`, and `ValueClassIdentity`, which is off by default: enable it with `-Xep:ValueClassIdentity:ERROR`. SpotBugs `DL_SYNCHRONIZATION_ON_BOXED_PRIMITIVE`. For tests, run with `-XX:+UnlockDiagnosticVMOptions -XX:DiagnoseSyncOnValueBasedClasses=1` to fail on a lock the static checks miss; the flag is diagnostic and needs the unlock before it.

Unverified: the exact list of classes that JEP 401 converts was not read.
