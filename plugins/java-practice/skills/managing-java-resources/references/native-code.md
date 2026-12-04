# FFM replaces JNI on JDK 25, and native access is opt-in per module

Item 66 on JDK 25. The platform now treats native access as a restricted capability that the application owner opts into, and the Foreign Function & Memory API (FFM, `java.lang.foreign`, final since JDK 22, JEP 454) replaces JNI for new bindings.

## Practice

- Profile first, and prefer a pure-Java library. Those reasons still hold: a native crash takes down the JVM.
- Write no new `native` methods. Call native libraries through FFM: `Linker`, `SymbolLookup`, `FunctionDescriptor`, `MemorySegment` and `Arena`. No C glue and no generated headers; `jextract` generates bindings from C headers.
- Run with `--enable-native-access=<module>` (or `ALL-UNNAMED` on the class path), scoped to the module that owns the native calls, not to everything.
- Keep any remaining JNI behind a small module-scoped boundary and enable native access for that module only.
- Off-heap memory: `MemorySegment` from an `Arena`, which checks bounds and lifetime. On-heap atomic or ordered access: `VarHandle` (JDK 9). Never `sun.misc.Unsafe`.
- Library authors document that the application must enable native access; the decision belongs to the application.

## JDK 25 warns on native access and on `Unsafe` memory access

- JEP 472 (JDK 24): loading a native library (`System.load`, `System.loadLibrary`, `Runtime.load`, `Runtime.loadLibrary`) or binding a `native` method from a module without native access prints a warning once per module, and later releases are expected to make it an error. FFM restricted methods warn the same way. `--illegal-native-access=allow|warn|deny` sets the mode; `warn` is the default.
- Test with `--illegal-native-access=deny` now. On JDK 25 the example below, run with `deny` and no `--enable-native-access`, fails with `IllegalCallerException: Illegal native access from an unnamed module`. With no flags it prints four `WARNING:` lines and then runs.
- JEP 471 (JDK 23) deprecates the memory-access methods of `sun.misc.Unsafe` for removal; JEP 498 (JDK 24) warns on first use. `--sun-misc-unsafe-memory-access=allow|warn|debug|deny`, default `warn` through JDK 27; `deny` throws `UnsupportedOperationException`. Use `debug` to find which dependency uses them, then upgrade it.

## Example

Prints `5` on JDK 25 with `--enable-native-access=ALL-UNNAMED`. javac `-Xlint:restricted` warns at the `downcallHandle` call.

```java
import java.lang.foreign.Arena;
import java.lang.foreign.FunctionDescriptor;
import java.lang.foreign.Linker;
import java.lang.foreign.MemorySegment;
import java.lang.foreign.ValueLayout;
import java.lang.invoke.MethodHandle;

// JNI needs a native declaration, C glue and System.loadLibrary:
//   static native long strlen(String s);
// FFM needs none of it. Run with --enable-native-access=ALL-UNNAMED (or the module name).
public final class Strlen {
    private static final MethodHandle STRLEN;
    static {
        Linker linker = Linker.nativeLinker();
        STRLEN = linker.downcallHandle(
            linker.defaultLookup().find("strlen").orElseThrow(),
            FunctionDescriptor.of(ValueLayout.JAVA_LONG, ValueLayout.ADDRESS));
    }

    static long of(String s) throws Throwable {
        try (Arena arena = Arena.ofConfined()) {
            MemorySegment c = arena.allocateFrom(s);
            return (long) STRLEN.invokeExact(c);
        }
    }

    public static void main(String[] args) throws Throwable {
        System.out.println(of("hello"));
    }
}
```

A Java callback that native code calls (an FFM upcall) must not block if virtual threads can reach it: blocking there pins the carrier on JDK 25 (see [pinning.md](../../writing-concurrent-java/references/pinning.md)).

## A JNI wrapper that cannot move yet gets native access on its own

A module that wraps a vendor's JNI library and cannot move yet: suppress the checks in that one wrapper (Checkstyle `SuppressionFilter` or `@SuppressWarnings`) and enable native access for it alone, with `--enable-native-access` or the `Enable-Native-Access` manifest attribute. `Unsafe` use inside a third-party dependency is not fixable in your code; find it with `--sun-misc-unsafe-memory-access=debug` and upgrade.

## Enforcement

- `java-native-method`: any method with the `native` modifier.
- `java-load-library`: `System.load`, `System.loadLibrary`, and the `Runtime.getRuntime()` forms.
- `java-sun-misc-unsafe`: `import sun.misc.Unsafe` and `Class.forName("sun.misc.Unsafe", ...)`. It does not cover `jdk.internal.misc.Unsafe` or wildcard imports.
- Checkstyle `IllegalToken` with `tokens=LITERAL_NATIVE` flags every `native` modifier. PMD `AvoidUsingNativeCode` flags only `System.loadLibrary`. PMD `UnsupportedJdkApiUsage` (7.21.0) and SpotBugs `UNS_UNSAFE_CALL` flag `Unsafe`.
- javac `-Xlint:removal` covers the deprecated `Unsafe` methods; `-Xlint:restricted` warns on FFM restricted methods. Add `-Werror` selectively to fail the build.
