# Reflection under strong encapsulation

How code reaches other code it cannot name at compile time, on a platform that now enforces integrity. Item numbers refer to Effective Java, 3rd edition.

## Deep reflection into the JDK fails since 17, and final-field writes warn from JDK 26 (Effective Java, item 65)

**Practice on JDK 25.** Create objects through interfaces, factories or `ServiceLoader`. Use reflection only to instantiate, or look up public members of, types you then use through an interface. Never call `setAccessible(true)` on members of classes you do not own. Where dynamic access is genuinely needed, use `MethodHandles.Lookup` and `VarHandle` through a lookup the target module has granted. Never write a `final` field reflectively. Bind data through constructors (records, `@JsonCreator`, constructor injection) so that no library has to write a `final` field either.

**Why it matters more now.**
- Since JDK 17 (JEP 403) every JDK internal except a few critical ones such as `sun.misc.Unsafe` is strongly encapsulated, and `--illegal-access` is gone. `setAccessible(true)` on a non-public member of a JDK `java.*` class throws `InaccessibleObjectException` unless the package is opened with `--add-opens` or the `Add-Opens` manifest attribute. An `opens` in `module-info.java`, or `--add-opens`, is an explicit, auditable grant.
- JDK 26 (JEP 500, not in 25) warns on the first reflective write to a `final` field (`Field::set`, and `Lookup::unreflectSetter`) per module. `--illegal-final-field-mutation=allow|warn|debug|deny` controls it; `warn` is the default and `deny` is announced as the future default. `--add-opens` alone no longer silences the warning. The JFR event `jdk.FinalFieldMutation` records offenders, method handles included. None of these flags exist on 25, so on 25 remove every reflective write to a `final` field, and run the test suite on a JDK 26 build with `--illegal-final-field-mutation=deny` to find the libraries that still do it.
- `MethodHandle` and `VarHandle` check access when the handle is created, the JIT can optimise `invokeExact`, `get` and `set`, and they respect the same encapsulation, so they are not a way around it.

**Where the final-field writes usually come from.** A library, not your own code: Jackson with `MapperFeature.ALLOW_FINAL_FIELDS_AS_MUTATORS`, which is on by default, and Mockito `@InjectMocks` into final fields. Constructor binding avoids both.

**Framework exceptions.** DI containers, serialisers, mappers and test utilities legitimately call `setAccessible(true)` on the application's own classes in an opened module or the unnamed module. Suppress the check at those call sites with a justification, or confine the calls to one helper class and suppress there.

**Example.**

```java
import java.lang.invoke.MethodHandle;
import java.lang.invoke.MethodHandles;
import java.lang.invoke.MethodType;
import java.lang.reflect.Field;
import java.util.ServiceLoader;

interface Codec { String encode(String s); }

class Settings {
    private final int timeoutMs;

    Settings(int timeoutMs) { this.timeoutMs = timeoutMs; }

    int timeoutMs() { return timeoutMs; }
}

// prefer: data binds through the canonical constructor, so nothing writes a field
record Limits(int timeoutMs, int retries) {}

final class Codecs {
    // avoid: breaks encapsulation and writes a final field; warns on JDK 26, fails under deny
    static void forceTimeout(Settings settings) throws ReflectiveOperationException {
        Field f = Settings.class.getDeclaredField("timeoutMs");
        f.setAccessible(true);
        f.set(settings, 5_000);
    }

    // prefer: find implementations through an interface
    static Codec load() {
        return ServiceLoader.load(Codec.class).findFirst().orElseThrow();
    }

    // prefer, when a dynamic call is unavoidable: a public method through a Lookup
    static String upper(String s) throws Throwable {
        MethodHandle mh = MethodHandles.lookup()
            .findVirtual(String.class, "toUpperCase", MethodType.methodType(String.class));
        return (String) mh.invokeExact(s);
    }
}
```

**Enforcement.**
- `java-set-accessible-true` (ast-grep: any `setAccessible(true)`, including the static array form).
- `java-class-forname-internal` (ast-grep: `Class.forName` of a `jdk.internal.*` or `sun.*` class; leaves out `com.sun.*` exported APIs, `sun.misc` and `sun.reflect`).
- PMD `AvoidAccessibilityAlteration`. Error Prone `ClassNewInstance`, `UnsafeReflectiveConstructionCast`, `RethrowReflectiveOperationExceptionAsLinkageError`. SpotBugs `REFLF_REFLECTION_MAY_INCREASE_ACCESSIBILITY_OF_FIELD`, `REFLC_REFLECTION_MAY_INCREASE_ACCESSIBILITY_OF_CLASS`. javac has no lint for deep reflection.
- A reflective final-field write cannot be found reliably from source; find it at run time on JDK 26 with `deny` or the JFR event.
- Whether a remaining reflective call could be an interface is judgement.
