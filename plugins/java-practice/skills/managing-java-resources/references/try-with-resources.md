# More JDK types are `AutoCloseable` by JDK 25, and each belongs in try-with-resources

Item 9 on JDK 25. The language feature has not changed since Java 9; what changed is how many JDK types are `AutoCloseable`.

## Practice

Every `AutoCloseable` you open and own is declared in a try-with-resources header, or named there as an existing effectively final variable (`try (in) { ... }`, Java 9). Never close it in a `finally` block: an exception from `close()` there replaces the exception from the body, while try-with-resources keeps the body's exception and attaches the close failure as suppressed. Resources close in reverse order of declaration.

Types that are easy to forget:

| Type | Closeable since | What `close()` does |
|---|---|---|
| `ExecutorService` | 19 | shuts down and waits for submitted tasks; re-asserts the interrupt status if interrupted while waiting |
| `HttpClient` | `close()` since 21 | waits until in-flight requests finish |
| `java.lang.foreign.Arena` (`ofConfined`, `ofShared`) | 22 (JEP 454) | frees the off-heap memory and invalidates every segment from it |
| `Stream` from `Files.lines`, `Files.list`, `Files.walk`, `Files.find` | 8 | releases the open file handle |

`Arena` rules (checked on JDK 25): a segment used after its arena closes throws `IllegalStateException`; closing an arena a second time also throws `IllegalStateException`, unlike most `close()` methods; `Arena.ofAuto().close()` throws `UnsupportedOperationException`; `Arena.global()` never frees. Choose `ofConfined` by default, `ofShared` only when several threads use the segments, and `ofAuto` only when there is no point at which to close.

If the build runs Error Prone, annotate a method that returns a resource its caller must close with `@MustBeClosed`; `MustBeClosedChecker` then forces callers into try-with-resources. Without Error Prone the annotation checks nothing, so state the duty in the Javadoc instead.

## A resource owned elsewhere is closed by its owner

A resource whose lifetime is owned elsewhere is not closed where it is used: one returned to the caller, stored in a field, closed by a framework (servlet streams, injected beans, pooled connections handed back by the pool), or a long-lived executor that is a bean or a field.

## Example

```java
import java.io.BufferedReader;
import java.io.IOException;
import java.io.Writer;
import java.lang.foreign.Arena;
import java.lang.foreign.ValueLayout;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.List;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.stream.Stream;

final class Resources {
    // avoid: a failure in close() hides the readLine failure
    static String firstLineOld(Path p) throws IOException {
        BufferedReader r = Files.newBufferedReader(p);
        try {
            return r.readLine();
        } finally {
            r.close();
        }
    }

    // prefer
    static String firstLine(Path p) throws IOException {
        try (BufferedReader r = Files.newBufferedReader(p)) {
            return r.readLine();
        }
    }

    // a resource handed over by the caller: name the variable in the header
    static void drain(BufferedReader in) throws IOException {
        try (in) {
            in.transferTo(Writer.nullWriter());
        }
    }

    // Files.lines, list, walk and find hold an open file handle
    static long countJavaFiles(Path dir) throws IOException {
        try (Stream<Path> files = Files.walk(dir)) {
            return files.filter(f -> f.toString().endsWith(".java")).count();
        }
    }

    // close() shuts the executor down and waits for submitted tasks
    static void runAll(List<Runnable> tasks) {
        try (ExecutorService executor = Executors.newVirtualThreadPerTaskExecutor()) {
            tasks.forEach(executor::submit);
        }
    }

    // off-heap memory released at the closing brace
    static int sumBytes(int n) {
        try (Arena arena = Arena.ofConfined()) {
            var segment = arena.allocate(n);
            int sum = 0;
            for (int i = 0; i < n; i++) sum += segment.get(ValueLayout.JAVA_BYTE, i);
            return sum;
        }
    }
}
```

## Enforcement

- `try-finally-close`: a `try` without a resource header whose `finally` closes a local declared before it. Misses locals returned or handed off.
- `executor-not-in-twr` (heuristic): a local `ExecutorService` from `Executors` that is not in a try-with-resources and not returned. Long-lived pools belong in fields or beans and are not reported.
- PMD `UseTryWithResources` flags a `finally` that calls `close`; PMD `CloseResource` flags a resource never closed and is silent on a try-with-resources header (PMD 7.30.0).
- Error Prone `MustBeClosedChecker`, `StreamResourceLeak` (`Files.list`, `walk`, `find`, `lines`), `CloseableProvides`. SpotBugs `OS_OPEN_STREAM`, `ODR_OPEN_DATABASE_RESOURCE`, `OBL_UNSATISFIED_OBLIGATION`.
- javac `-Xlint:try`: on JDK 25 it warns when a resource variable is never referenced in the body, and when a resource type's `close()` can throw `InterruptedException`.
- Suppress a resource owned elsewhere with `@SuppressWarnings("MustBeClosedChecker")`, `@SuppressWarnings("StreamResourceLeak")` or PMD `// NOPMD` with a reason.
