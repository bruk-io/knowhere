# On JDK 25 the workload picks the executor, and limits are explicit

Items 80 and 84 on JDK 25. Virtual threads (JEP 444) are final since JDK 21; structured concurrency is still preview in 25 (JEP 505) and is not the default.

## Virtual threads for blocking work, a core-sized platform pool for CPU work (item 80)

Keep the split between the task and the thing that runs it, and never start a raw `Thread` for work. What changed is how the executor is chosen: by workload, not by a pool size.

| Workload | Executor | Why |
|---|---|---|
| Blocking or I/O-bound (HTTP, JDBC, file, queue) | `Executors.newVirtualThreadPerTaskExecutor()` in try-with-resources | A virtual thread is cheap while it waits. One per task; never pooled or reused. |
| CPU-bound (parsing, hashing, number crunching) | `Executors.newFixedThreadPool(availableProcessors())` or a `ForkJoinPool` | The virtual-thread scheduler does not time-share. A computing virtual thread keeps its carrier until it blocks. |
| Short CPU-only steps in a `CompletableFuture` chain | the common pool, passed explicitly as `ForkJoinPool.commonPool()` | Naming it records the choice. |

The CPU-bound row is a latency outage, not a missed speed-up. On JDK 25 with two carriers, two virtual threads spinning for 2 s delayed a third virtual thread's 10 ms sleep to 2,010 ms: as many computing tasks as there are carriers stall every other virtual thread in the process. Oracle's JDK 25 guide says the same: virtual threads are for throughput, not for long-running CPU-intensive work.

### Leaving a fixed pool removes its cap on downstream calls

A fixed pool of 50 threads also meant at most 50 concurrent calls downstream. Once requests or tasks run on virtual threads, that cap is gone and every database and service sees as many concurrent calls as there are requests. Replace it on purpose:

- Wrap each downstream call that has no pool of its own in a `Semaphore`. A virtual thread waiting on a `Semaphore` costs what a task queued for a pooled thread cost.
- Do not put a `Semaphore` in front of a connection pool, which already limits. Its acquisition timeout becomes the failure mode, so size the pool and set that timeout deliberately.
- Spring's `SimpleAsyncTaskExecutor`, which the virtual-thread switch installs, has no concurrency limit unless `setConcurrencyLimit` is set; once set, submitters block at the limit.

### `*Async` without an executor runs on the shared common pool

`supplyAsync`, `runAsync` and every `*Async` stage method without an executor run on `ForkJoinPool.commonPool()` (on JDK 25 a one-argument `supplyAsync` ran on `ForkJoinPool.commonPool-worker-1`). That pool is sized to the cores and shared with parallel streams, so one blocking call there holds a worker the whole JVM depends on. Always pass an executor: a virtual-thread executor for blocking work.

### In Spring Boot, one property replaces hand-built virtual-thread executors

- Spring Boot: set `spring.threads.virtual.enabled=true` instead of building executors in application code. On Java 21+ it makes the auto-configured task executor a `SimpleAsyncTaskExecutor` on virtual threads and the scheduler a `SimpleAsyncTaskScheduler`, which ignores pooling properties. Unverified: whether the switch also moves the embedded web server's request threads.
- A long-lived daemon thread with a custom name, or platform-thread code inside a framework, may still create a `Thread` directly.

### Example

```java
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.CompletionException;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;
import java.util.concurrent.Semaphore;
import java.util.stream.LongStream;

final class Fetcher {
    private static final Semaphore DOWNSTREAM = new Semaphore(50);   // the cap the old pool gave
    private final HttpClient client = HttpClient.newHttpClient();
    private final ExecutorService io = Executors.newVirtualThreadPerTaskExecutor();

    // avoid: a pool size doubling as the throttle for blocking calls
    List<String> fetchAllPooled(List<URI> uris) throws Exception {
        var pool = Executors.newFixedThreadPool(50);
        try {
            var futures = new ArrayList<Future<String>>();
            for (URI u : uris) futures.add(pool.submit(() -> get(u)));
            var out = new ArrayList<String>();
            for (var f : futures) out.add(f.get());
            return out;
        } finally {
            pool.shutdown();
        }
    }

    // prefer: one virtual thread per task, a semaphore for the limit
    List<String> fetchAll(List<URI> uris) throws Exception {
        try (var executor = Executors.newVirtualThreadPerTaskExecutor()) {
            var futures = uris.stream()
                .map(u -> executor.submit(() -> limited(u)))
                .toList();
            var out = new ArrayList<String>();
            for (var f : futures) out.add(f.get());
            return out;
        }
    }

    // avoid: no executor, so the blocking call occupies a common-pool worker
    CompletableFuture<String> fetchLaterOnCommonPool(URI u) {
        return CompletableFuture.supplyAsync(() -> limitedUnchecked(u));
    }

    // prefer: name the executor
    CompletableFuture<String> fetchLater(URI u) {
        return CompletableFuture.supplyAsync(() -> limitedUnchecked(u), io);
    }

    // CPU-bound: platform threads, one per core
    static long sumOfSquares() throws Exception {
        int cores = Runtime.getRuntime().availableProcessors();
        try (var pool = Executors.newFixedThreadPool(cores)) {
            return pool.submit(() -> LongStream.range(0, 50_000_000).map(x -> x * x).sum()).get();
        }
    }

    private String limited(URI u) throws Exception {
        DOWNSTREAM.acquire();
        try {
            return get(u);
        } finally {
            DOWNSTREAM.release();
        }
    }

    private String limitedUnchecked(URI u) {
        try {
            return limited(u);
        } catch (Exception e) {
            throw new CompletionException(e);
        }
    }

    private String get(URI u) throws Exception {
        return client.send(HttpRequest.newBuilder(u).build(),
                           HttpResponse.BodyHandlers.ofString()).body();
    }
}
```

`ExecutorService` is `AutoCloseable` since JDK 19: leaving the try-with-resources block waits for the submitted tasks.

### Enforcement

- `raw-thread-start`: `new Thread(...).start()`, or `start()` on a local declared with `new Thread(...)`. Misses `Thread` fields and subclasses.
- `completable-future-default-pool`: one-argument `supplyAsync` and `runAsync`. Misses static-imported calls and the `*Async` stage methods. Passing `ForkJoinPool.commonPool()` explicitly silences it.
- `fixed-pool-for-io` (heuristic): `newFixedThreadPool` not sized by an inline `availableProcessors()` call. It cannot know whether the tasks block, and it fires on a pool sized from a `cores` variable.
- Error Prone: `FutureReturnValueIgnored`, `DeadThread`, `ErroneousThreadPoolConstructorChecker`, `ThreadBuilderNameWithPlaceholder`. SpotBugs: `SC_START_IN_CTOR`, `RU_INVOKE_RUN`. PMD `DoNotUseThreads` also flags the virtual-thread executor; leave it off.
- Judgement: whether a task blocks or computes, and where each limit goes.

## Virtual threads are daemon, unnamed and fixed at normal priority

Virtual threads are always daemon threads, run at `NORM_PRIORITY` whatever `setPriority` is given, and have an empty name unless one is set. `setDaemon(false)` throws. Name them through a builder factory:

```java
import java.util.concurrent.Executors;
import java.util.concurrent.ThreadFactory;

public final class Named {
    public static void main(String[] args) throws Exception {
        ThreadFactory factory = Thread.ofVirtual().name("order-", 0).factory();
        try (var executor = Executors.newThreadPerTaskExecutor(factory)) {
            System.out.println(executor.submit(() -> Thread.currentThread().getName()).get());
        }
        Thread t = Thread.ofVirtual().unstarted(() -> {});
        t.setPriority(Thread.MAX_PRIORITY);
        System.out.println(t.getPriority() + " " + t.isDaemon());   // prints "5 true"
    }
}
```

## Priority is ignored on virtual threads, so coordinate through state (item 84)

Do not use thread priorities, `Thread.yield` or a sleep to make code correct. Coordinate with a latch, a queue, a future or a lock that states the condition. On virtual threads priority is ignored outright (the example above prints 5 after `setPriority(MAX_PRIORITY)`), so priority tuning cannot even express an intent.

Enforcement: `thread-scheduler` (`Thread.yield()`, `setPriority` on the current thread, on a `Thread.X_PRIORITY` argument, or on a local declared with `new Thread(...)`); Error Prone `ThreadPriorityCheck`.
