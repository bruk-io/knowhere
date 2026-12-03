# Scoped values on JDK 25 stop at the executor boundary

Part of item 80 on JDK 25: how per-request or per-task context reaches the code that runs a task.

## Only preview `StructuredTaskScope` forks inherit a binding on 25

- `ScopedValue` (JEP 506) is final in 25; no `--enable-preview`. A binding made with `ScopedValue.where(KEY, value).run(...)` or `.call(...)` is visible in the thread that made it, for the duration of that call. It cannot be rebound part-way through the way `MDC.put` is used. `orElse(null)` throws in the final API.
- Bindings reach another thread only when that thread is forked by a `StructuredTaskScope`, and structured concurrency is preview in 25 (JEP 505, fifth preview; still preview in 26 and 27, and the non-preview form, JEP 543, is integrated for 28 but in no GA release). JEP 506 says legacy thread management such as `ForkJoinPool` does not inherit bindings.
- So on 25 without preview: a task submitted to any executor, virtual-thread executors included, sees the scoped value as unbound. On JDK 25, `TENANT.get()` inside such a task threw `NoSuchElementException: ScopedValue not bound`.
- `ThreadLocal` is not deprecated. Thread-locals for context are still fine.

## Practice

- Use a `ScopedValue` for a value bound once at an entry point (a servlet filter, a message listener) and read further down the same thread.
- When the work fans out to an executor, read the value before submitting and pass it into the task as an argument or a captured local.
- Leave framework-owned `ThreadLocal` context alone: Spring Security's `SecurityContextHolder` (a `ThreadLocal` by default), SLF4J MDC and Spring transaction synchronisation. Carry it into tasks with the framework's own propagation, for example a Spring `TaskDecorator`. Do not replace it with a `ScopedValue`.
- Do not use a `ThreadLocal` as a cache for an expensive, mutable, non-thread-safe object on virtual threads. They are never reused, so each task rebuilds the object. Use an immutable shared object instead (`DateTimeFormatter`, not `SimpleDateFormat`) or a bounded pool. On a bounded platform pool (CPU-bound work, a driver's buffers) the cache still pays off.
- `StructuredTaskScope` needs `--enable-preview` on 25; use `newVirtualThreadPerTaskExecutor()` with try-with-resources and `invokeAll` or `invokeAny` instead.

## Example

Runs on JDK 25 without preview and prints `acme/a acme/b`, then `executor task: java.util.NoSuchElementException: ScopedValue not bound`.

```java
import java.util.List;
import java.util.concurrent.ExecutionException;
import java.util.concurrent.Executors;

public final class RequestContext {
    static final ScopedValue<String> TENANT = ScopedValue.newInstance();

    // entry point (a servlet filter, a message listener): bind once
    static String serve(String tenant, List<String> ids) throws Exception {
        return ScopedValue.where(TENANT, tenant).call(() -> render(ids));
    }

    static String render(List<String> ids) throws Exception {
        String tenant = TENANT.get();                  // same thread: bound
        try (var executor = Executors.newVirtualThreadPerTaskExecutor()) {
            var futures = ids.stream()
                .map(id -> executor.submit(() -> load(tenant, id)))   // pass the value in
                .toList();
            var out = new StringBuilder();
            for (var f : futures) out.append(f.get()).append(' ');
            return out.toString().strip();
        }
    }

    // the mistake: the task reads the scoped value in another thread
    static String renderBroken(List<String> ids) throws Exception {
        try (var executor = Executors.newVirtualThreadPerTaskExecutor()) {
            return executor.submit(() -> load(TENANT.get(), ids.getFirst())).get();
        }
    }

    static String load(String tenant, String id) { return tenant + "/" + id; }

    public static void main(String[] args) throws Exception {
        System.out.println(serve("acme", List.of("a", "b")));
        try {
            ScopedValue.where(TENANT, "acme").call(() -> renderBroken(List.of("a")));
        } catch (ExecutionException e) {
            System.out.println("executor task: " + e.getCause());
        }
    }
}
```

## Enforcement

- `threadlocal-cache` (review hint, never a warning): `ThreadLocal.withInitial` whose supplier creates an object, uses `::new` or calls `getInstance`. It cannot see which threads run the code, and it fires on a cheap `new AtomicInteger()` holder.
- Error Prone `ThreadLocalUsage` (a `ThreadLocal` not in a static field). SpotBugs `STCAL_INVOKE_ON_STATIC_DATE_FORMAT_INSTANCE` for the shared `SimpleDateFormat` mistake.
- `scoped-value-read-in-task` (heuristic hint): `get()` on a `ScopedValue` field declared in the same file, inside a lambda passed to `submit`, `execute`, `invokeAll`, `invokeAny`, `supplyAsync` or `runAsync`. It flags `renderBroken` above. It matches code shape, so a read inside a helper method the task calls, or inside a `*Async` stage method, is missed, and a task that binds the value itself before reading it is a false positive; still review tasks submitted from code that binds scoped values.
