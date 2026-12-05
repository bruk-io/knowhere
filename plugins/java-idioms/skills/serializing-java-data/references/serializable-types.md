# Records and enums for the types that must be `Serializable`

Items 86 and 89 on JDK 25.

## Only for a framework or protocol, then as a record, with `-Xlint:serial` doing the checking (item 86)

Add it only when a framework or protocol requires it. Then:

- Prefer a record or an enum. A record's serial form is fixed by its components, the canonical constructor runs on the way in, and the `serialVersionUID` match is waived (default `0L`). An enum's form is the constant name.
- On every other serializable class declare `private static final long serialVersionUID` and mark it `@Serial`.
- Never make a class serializable that is meant to be extended, or that holds sensitive state.

`@Serial` (JDK 14, source retention) marks `serialVersionUID`, `serialPersistentFields`, `writeObject`, `readObject`, `readObjectNoData`, `writeReplace` and `readResolve`, the way `@Override` marks overrides. It documents intent; it is not a security control and javac does not check it reliably. On javac 25 `@Serial` on a non-private `readObject` gave the same warning as without it, and `@Serial` on an ordinary field, or on a `serialVersionUID` in a class that is not serializable, gave no warning. Rely on `-Xlint:serial` instead.

`javac -Xlint:serial` is off by default; enable it as a warning. Since JDK 18 it warns on a missing or mis-declared `serialVersionUID`, on serialization methods declared so that serialization ignores them (a non-private `readObject`, a `readObject` in a record, a `serialVersionUID` in an enum), and on non-transient instance fields of non-serializable type. It does not warn about a `readObject` that skips validation, and a plain `Serializable` record gets no warning.

Exceptions need a decision before `-Werror`. Every `Throwable` is `Serializable`, so each custom exception without a UID warns, and so does one with a non-transient field of non-serializable type. `@SuppressWarnings("serial")` on an exception class that is never serialized is an accepted choice, and better than adding a `serialVersionUID` and `transient` only to clear the build. Turn on `-Werror` after the exceptions are handled.

```java
import java.io.Serializable;
import java.util.HashMap;
import java.util.Map;

// avoid: implicit UID, public mutable state, open to subclassing
class SettingsOld implements Serializable {
    public Map<String, String> values = new HashMap<>();
}

// prefer: a record with an immutable component
record Settings(Map<String, String> values) implements Serializable {
    Settings { values = Map.copyOf(values); }
}
```

Enforcement:

- javac `-Xlint:serial`.
- PMD `MissingSerialVersionUID` is silent on records in PMD 7.30.0, so it is safe to enable in record-heavy code. PMD `NonSerializableClass` flags non-transient fields of non-serializable type and skips classes with custom serialization methods.
- SpotBugs `SE_NO_SERIALVERSIONID`, `SE_BAD_FIELD`, `SE_INNER_CLASS`, `SE_METHOD_MUST_BE_PRIVATE`, `SE_NO_SUITABLE_CONSTRUCTOR`, `SE_COMPARATOR_SHOULD_BE_SERIALIZABLE`.
- `implements-serializable`: every direct `implements Serializable`, as a review trigger. False positives are framework-required types (servlet session attributes, some caches, comparators held by a serialized `TreeMap`); suppress with a comment naming the requirement.
- Checkstyle has no serialization check, and none was found in Error Prone for a missing `serialVersionUID`.

## Records deserialize to new instances; only an enum constant stays unique (item 89)

For a singleton or any type whose instances must stay unique, use an enum. Deserializing an enum constant returns the existing constant (on JDK 25 a round trip returned the same instance), and the platform ignores any `readObject`, `writeObject`, `readResolve`, `writeReplace` or `serialVersionUID` declared on it. Better still, do not make a singleton serializable at all.

A record cannot stay unique: deserialization calls the canonical constructor, so every read makes a new instance (on JDK 25 a round-tripped empty record was a different object). `readResolve` still works on records and classes, but it is a method you wrote and must keep right; an enum's guarantee comes from the platform.

```java
import java.io.Serial;
import java.io.Serializable;

// avoid: uniqueness depends on readResolve being present and correct
final class RegistryOld implements Serializable {
    static final RegistryOld INSTANCE = new RegistryOld();
    private RegistryOld() {}
    @Serial private Object readResolve() { return INSTANCE; }
}

// prefer
enum Registry { INSTANCE }
```

Enforcement: SpotBugs `SING_SINGLETON_IMPLEMENTS_SERIALIZABLE`, `SE_READ_RESOLVE_MUST_RETURN_OBJECT`, `SE_PRIVATE_READ_RESOLVE_NOT_INHERITED` (advisory when the class is final). javac `-Xlint:serial` warns on a `serialVersionUID` in an enum.
