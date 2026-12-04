# Finalization is deprecated for removal, and an `Arena` replaces most cleaners

Item 8 on JDK 25. Finalization is deprecated for removal (JEP 421, JDK 18) and still enabled by default in 25, 26 and 27.

## Practice

Choose in this order:

1. A known close point: make the type `AutoCloseable` and close it with try-with-resources ([try-with-resources.md](try-with-resources.md)).
2. Off-heap memory: an `Arena`. `ofConfined` or `ofShared` in try-with-resources; `Arena.ofAuto()` when there is no close point, which gives memory released by the GC with no `Cleaner` of your own.
3. A resource FFM does not manage (a temporary file, a handle owned by a library) that would leak if an instance is dropped without `close()`: register a `Cleaner` action as a backstop, and have `close()` call `Cleanable.clean()`.
4. Never `finalize()`, and never `System.runFinalization()` or `Runtime.runFinalization()`.

Never rely on a cleaner for correctness, flushing or timing: there is no guarantee it runs, including at `System.exit`.

Rules for a `Cleaner` action, from its javadoc:

- It must not refer to the object it cleans up after. A lambda or an inner class captures `this` easily, often through an instance field or method; use a static nested class that holds only the state to release.
- It must be quick and thread-safe. Exceptions it throws are ignored.
- `Cleanable.clean()` runs the action at most once, so `close()` calls it and a second `close()` does nothing.

`Reference.reachabilityFence(obj)` (JDK 9), in a `finally` after the last use, keeps an object reachable while a method still uses a native handle it owns.

## Finalization is still on by default in 25 and is being removed piece by piece

- `Object.finalize()` is `@Deprecated(since="9", forRemoval=true)` and `Runtime.runFinalization()` is `@Deprecated(since="18", forRemoval=true)`, so javac emits `[removal]` warnings on overrides and calls.
- JEP 421 plans three phases: deprecated and enabled by default (since 18, still the case in 25 to 27), disabled by default, then removed. JDK 26 removes finalization from the Image I/O stream classes; JDK 27 removes `ThreadPoolExecutor.finalize()`, so a subclass calling `super.finalize()` stops compiling there. Remove such calls now.
- To find out whether anything still depends on finalizers, run the same test suite or load test twice, once with `--finalization=disabled`, and compare. That flag turns off all finalizers, the JDK's own included, and is meant for testing. Unverified: JEP 421 says that with it JFR emits no `jdk.FinalizerStatistics` events and `jcmd <pid> GC.finalizer_info` reports finalization disabled; neither was run.

## Example

```java
import java.io.IOException;
import java.lang.foreign.Arena;
import java.lang.foreign.MemorySegment;
import java.lang.ref.Cleaner;
import java.nio.file.Files;
import java.nio.file.Path;

// avoid: deletion happens at some unknown time, or never
class ScratchFileOld {
    private final Path path;
    ScratchFileOld() throws IOException { this.path = Files.createTempFile("scratch", ".tmp"); }

    @Override @SuppressWarnings({"removal", "deprecation"})
    protected void finalize() throws Throwable {
        try { Files.deleteIfExists(path); } finally { super.finalize(); }
    }
}

// prefer: close() is the contract; the Cleaner only catches a leaked instance
final class ScratchFile implements AutoCloseable {
    private static final Cleaner CLEANER = Cleaner.create();

    // static nested class: it cannot capture the ScratchFile it cleans up after
    private static final class Delete implements Runnable {
        private final Path path;
        Delete(Path path) { this.path = path; }
        @Override public void run() {
            try { Files.deleteIfExists(path); } catch (IOException ignored) { }
        }
    }

    private final Path path;
    private final Cleaner.Cleanable cleanable;

    ScratchFile() throws IOException {
        this.path = Files.createTempFile("scratch", ".tmp");
        this.cleanable = CLEANER.register(this, new Delete(path));
    }

    Path path() { return path; }

    @Override public void close() { cleanable.clean(); }   // runs the action at most once
}

// off-heap memory needs no Cleaner of your own
final class Buffers {
    static void scoped() {
        try (Arena arena = Arena.ofConfined()) {
            MemorySegment buffer = arena.allocate(1024);
            buffer.fill((byte) 0);
        }                                                    // freed here
    }

    static MemorySegment unscoped() {
        return Arena.ofAuto().allocate(1024);                // freed by the GC once unreachable
    }
}
```

On JDK 25, closing a `ScratchFile` deletes the file, and closing it again is a no-op.

## Enforcement

- `no-run-finalization`: `System.runFinalization()` and `Runtime.getRuntime().runFinalization()`.
- `cleaner-lambda-captures-this`: `register(this, ...)` with a lambda that mentions `this` or calls an instance method unqualified, or a `this::method` reference. It misses a lambda that captures an instance field implicitly, so review every lambda or anonymous class passed to `register`.
- Error Prone `Finalize` (on by default) or Checkstyle `NoFinalizer` for any `finalize` override; pick one. Error Prone `UnsafeFinalization` for a native pointer passed from a class with a finalizer. The PMD `Finalize*` rules and SpotBugs `FI_*` patterns check the shape of `finalize` and are redundant once the override is banned.
- javac `-Xlint:removal` (on by default) warns on overriding or calling `finalize` and calling `runFinalization`; add `-Werror` to make it a gate.
- False positive: a library that must still support consumers before JDK 18 may keep a `finalize()` with `@SuppressWarnings("Finalize")` and a comment linking its removal ticket.
