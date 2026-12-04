---
description: Guides concurrent Java on JDK 25 - choosing an executor for blocking versus CPU-bound work, virtual threads, limits on downstream calls, `CompletableFuture`, `ScopedValue` and `ThreadLocal` context, locks and pinning, lazy initialisation, parallel streams and documenting thread safety. Load before writing, reviewing, debugging or advising on code that starts threads, submits tasks, shares mutable state or sizes a pool, even a small change. Without it Claude gets these wrong on JDK 25 - CPU-bound work on virtual threads, which holds every carrier and stalls the rest of the process; reading a `ScopedValue` inside an executor task, where it is unbound because only preview `StructuredTaskScope` forks inherit it; blocking in a static initialiser or JVM-started class loading, which still pins; rewriting `synchronized` to `ReentrantLock` to avoid pinning, which JDK 24 already fixed; `CompletableFuture.supplyAsync` with no executor, which blocks the shared common pool; dropping a fixed pool without a `Semaphore` in its place; and `-Djdk.tracePinnedThreads`, which 25 silently ignores.
---

# Writing concurrent Java on JDK 25

Covers Effective Java items 48 and 78 to 84, brought up to date for JDK 25 (the current LTS). Preview features (structured concurrency, stable values) are never the default: nothing here needs `--enable-preview`.

## Where to read

| Situation | Reference |
|---|---|
| Picking an executor or pool, virtual threads, `CompletableFuture`, limiting calls to a database or service, Spring's virtual-thread switch, thread names, priorities, `Thread.yield` | [executors-and-virtual-threads.md](references/executors-and-virtual-threads.md) |
| Per-request context, `ScopedValue`, `ThreadLocal`, MDC or security context inside tasks, `StructuredTaskScope` | [context-and-scoped-values.md](references/context-and-scoped-values.md) |
| Shared mutable fields, `synchronized` versus `ReentrantLock`, `volatile`, atomics, `wait` and `notify`, documenting thread safety | [shared-state-and-locks.md](references/shared-state-and-locks.md) |
| A virtual thread pinned or stalled, JFR pinning events, static initialisers, class loaders, FFM upcalls | [pinning.md](references/pinning.md) |
| A field or singleton built on first use, double-checked locking, `StableValue` | [lazy-initialisation.md](references/lazy-initialisation.md) |
| `parallel()`, `parallelStream()`, concurrent I/O fan-out from a stream, `Gatherers.mapConcurrent` | [parallel-streams.md](references/parallel-streams.md) |

## The traps that matter most

- Blocking work runs on `Executors.newVirtualThreadPerTaskExecutor()` in try-with-resources, one virtual thread per task, never pooled. CPU-bound work runs on a platform pool sized by `availableProcessors()`. A computing virtual thread keeps its carrier until it blocks: on JDK 25, two spinning tasks on two carriers delayed another virtual thread's 10 ms sleep to 2 s.
- Leaving a fixed pool removes the cap it put on downstream calls. Wrap each downstream call that has no pool of its own in a `Semaphore`. A connection pool already limits; size it and set its acquisition timeout instead.
- Pass an executor to `supplyAsync`, `runAsync` and every `*Async` stage. Without one the task runs on `ForkJoinPool.commonPool()`, which parallel streams share.
- `ScopedValue` is final in 25, but only `StructuredTaskScope` forks inherit a binding, and they are preview. In an executor task `get()` throws `NoSuchElementException`. Read the value before submitting and pass it in. The `scoped-value-read-in-task` hint flags the common shape. Leave Spring Security, MDC and transaction context to the framework's own propagation.
- On JDK 24 and later, pinning is no longer a reason to replace `synchronized` or `Object.wait()` with `ReentrantLock` or a `Condition`. That is not leave to block under a lock: with either kind, hold it only for the state change, with no I/O or remote call inside. What still pins on 25: blocking in a static initialiser, in class loading the JVM starts (`Class.forName`, implicit resolution), and in an FFM upcall.
- `-Djdk.tracePinnedThreads` does nothing on 25. Use the JFR event `jdk.VirtualThreadPinned` with a 0 ms threshold.
- Lazy values: a holder class for statics, a `volatile` field read into a local for instance fields. A holder's initialiser must not block; the `blocking-in-static-initialiser` hint flags known blocking calls there.
- Never use priorities, `Thread.yield` or a sleep for correctness. Virtual threads ignore priority.

## Checking the result

ast-grep check ids: `raw-thread-start`, `completable-future-default-pool`, `fixed-pool-for-io` (heuristic), `threadlocal-cache` (review hint only), `scoped-value-read-in-task` (heuristic hint), `blocking-in-static-initialiser` (heuristic hint), `wait-notify`, `thread-scheduler`, `lazy-getter-nonvolatile`, `parallel-stream`.

Linter rules: Error Prone `DoubleCheckedLocking`, `GuardedBy`, `NonAtomicVolatileUpdate`, `WaitNotInLoop`, `ThreadPriorityCheck`, `FutureReturnValueIgnored`, `ClassInitializationDeadlock`; SpotBugs `DC_DOUBLECHECK`, `SWL_SLEEP_WITH_LOCK_HELD`. Leave PMD `AvoidSynchronizedAtMethodLevel`, `AvoidSynchronizedStatement`, `AvoidUsingVolatile` and `DoNotUseThreads` off: the first rests on stale pinning advice and the others flag correct code.

No check can tell blocking work from CPU-bound work, see where a limit belongs, or find blocking I/O held under a lock: review those by hand. The two hints above are heuristics that match code shape: a read or a blocking call inside a helper method is beyond them, so a clean run proves neither. For pinning, record `jdk.VirtualThreadPinned` in tests (recipe in [pinning.md](references/pinning.md)).
