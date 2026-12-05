---
description: Guides resource lifetimes in Java on JDK 25 - try-with-resources for every `AutoCloseable` (executors, `HttpClient`, `Files.walk` streams, FFM arenas), cleaners as a backstop only, finalization on its way out, leaks through long-lived holders, and native code through FFM instead of JNI or `sun.misc.Unsafe`. Load before writing, reviewing, debugging or advising on code that opens files, sockets, executors, clients or off-heap memory, registers listeners, or calls native libraries, even a small change. Without it Claude gets these wrong on JDK 25 - a hand-written `Cleaner` where an `Arena` fits (`ofConfined` in try-with-resources, or `ofAuto` with no close point); a `Cleaner` action that captures the object it cleans up after; overriding `finalize()`, deprecated for removal and gone from `ThreadPoolExecutor` in 27; closing in `finally`, which loses the body's exception; leaving an `ExecutorService` or `Files.lines` stream unclosed; assuming `Arena.close()` is idempotent like other `close()` methods; and writing new `native` methods or `System.loadLibrary` calls instead of FFM with `--enable-native-access` scoped to one module.
---

# Managing Java resources on JDK 25

Covers Effective Java items 7, 8, 9 and 66, brought up to date for JDK 25 (the current LTS). Preview features are never the default: nothing here needs `--enable-preview`.

## Where to read

| Situation | Reference |
|---|---|
| Opening and closing files, streams, sockets, JDBC objects, executors, `HttpClient`, arenas; `try`/`finally`; `@MustBeClosed` | [try-with-resources.md](references/try-with-resources.md) |
| `finalize()`, `Cleaner`, `PhantomReference`, off-heap memory lifetime, `Arena.ofAuto`, `--finalization=disabled` | [finalizers-cleaners-and-arenas.md](references/finalizers-cleaners-and-arenas.md) |
| A memory leak, listeners or callbacks that are never removed, caches, registries, statics, nulling references | [object-lifetimes.md](references/object-lifetimes.md) |
| JNI, `native` methods, `System.loadLibrary`, FFM downcalls and upcalls, `sun.misc.Unsafe`, `--enable-native-access` | [native-code.md](references/native-code.md) |

## The traps that matter most

- Every `AutoCloseable` you open and own goes in a try-with-resources header. Never `close()` in `finally`: a close failure there replaces the body's exception. Easy to forget: `ExecutorService` (closeable since 19, waits for tasks), `HttpClient` (21), `Arena` (22), and the streams from `Files.lines`, `list`, `walk` and `find`.
- Off-heap memory belongs to an `Arena`: `ofConfined` by default, `ofShared` when several threads use the segments, `ofAuto` only when there is no close point. Closing an arena twice throws `IllegalStateException`, and so does touching a segment after its arena closes.
- A `Cleaner` is only a backstop behind `close()`, for a resource FFM does not manage. Its action is a static nested class that never refers to the owner; `close()` calls `Cleanable.clean()`.
- Never override `finalize()` or call `runFinalization()`. Both are deprecated for removal; finalization is still on by default in 25. Test with `--finalization=disabled` to find hidden dependence.
- A long-lived holder (bus, registry, cache, static) keeps whatever it references alive. Return an `AutoCloseable` handle from registration, or hold the target weakly when the holder cannot know when the owner is done.
- New native bindings use FFM (`java.lang.foreign`), not `native` methods. Enable native access for the owning module only, and test with `--illegal-native-access=deny`. Replace `sun.misc.Unsafe` with `VarHandle` or `MemorySegment`.

## Checking the result

ast-grep check ids: `try-finally-close`, `executor-not-in-twr` (heuristic), `no-run-finalization`, `cleaner-lambda-captures-this`, `java-native-method`, `java-load-library`, `java-sun-misc-unsafe`.

Linter rules: PMD `UseTryWithResources`, `CloseResource`; Error Prone `MustBeClosedChecker`, `StreamResourceLeak`, `Finalize`, `UnsafeFinalization`; Checkstyle `NoFinalizer` and `IllegalToken` with `LITERAL_NATIVE`; SpotBugs `OS_OPEN_STREAM`, `OBL_UNSATISFIED_OBLIGATION`, `UNS_UNSAFE_CALL`; javac `-Xlint:try`, `-Xlint:removal`, `-Xlint:restricted`.

Leaks through long-lived holders have no static check: find them with JFR and heap dumps, and review who owns each registration.
