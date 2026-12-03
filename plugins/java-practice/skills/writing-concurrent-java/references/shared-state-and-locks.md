# Since JDK 24, pinning no longer decides the choice of lock

Items 78, 79, 81 and 82 on JDK 25. The rules are the same as before virtual threads; what changed is that one folk rule beside them, "avoid `synchronized` because it pins virtual threads", is retired by JEP 491 (final in JDK 24).

## Pick `synchronized` or `ReentrantLock` on merit, not for pinning (item 78)

A field that one thread writes and another reads needs a happens-before edge on both sides: a lock held for the write and the read, a `volatile` field for a single value that is only ever replaced, or an atomic (`AtomicLong`, `LongAdder`, `AtomicReference`) for read-modify-write on one variable. A `volatile` field does not make `count++` atomic.

On JDK 24 and later `synchronized` no longer pins a virtual thread, so choose between `synchronized` and `java.util.concurrent.locks` on their merits. JEP 491 favours `synchronized` for simple cases in new code, and existing `ReentrantLock` migrations need not be reverted. Code that must still run on JDK 21 to 23 may still need `ReentrantLock` where it blocks under a lock.

Enforcement: Error Prone `GuardedBy`, `NonAtomicVolatileUpdate`, `SynchronizeOnNonFinalField`, `LockNotBeforeTry`, `UnsynchronizedOverridesSynchronized`. Leave PMD `AvoidUsingVolatile` off: it flags every `volatile` field.

## Thousands of virtual threads make a long critical section costlier (item 79)

Inside a critical section do only the state change. No blocking I/O, no remote calls, and no callbacks, listeners or overridable methods: they can block, take other locks and deadlock, or re-enter and see half-updated state. With thousands of virtual threads contending for the same monitor, a long critical section costs more than it did on a 200-thread pool.

```java
import java.util.HashMap;
import java.util.Map;
import java.util.function.Function;

final class PriceCache {
    private final Map<String, Long> prices = new HashMap<>();
    private final Function<String, Long> remote;

    PriceCache(Function<String, Long> remote) { this.remote = remote; }

    // avoid: the remote call runs while every other caller waits on the monitor
    long refreshHoldingLock(String sku) {
        synchronized (this) {
            long p = remote.apply(sku);
            prices.put(sku, p);
            return p;
        }
    }

    // prefer: call out first, lock only for the update
    long refresh(String sku) {
        long p = remote.apply(sku);
        synchronized (this) {
            prices.put(sku, p);
        }
        return p;
    }

    synchronized Long cached(String sku) { return prices.get(sku); }
}
```

Pinning is no longer a reason to rewrite `synchronized` to `ReentrantLock` on JDK 24 and later. Under JFR on JDK 25, sleeping or taking from a `BlockingQueue` inside `synchronized`, and blocking while holding or waiting for a `ReentrantLock`, recorded no pinning. That settles only the pinning question: blocking under either kind of lock still makes every other caller wait, so the rule above applies to both. What still pins is in [pinning.md](pinning.md).

Enforcement: heuristic. SpotBugs `SWL_SLEEP_WITH_LOCK_HELD`, `JLM_JSR166_UTILCONCURRENT_MONITORENTER`; Error Prone `ClassInitializationDeadlock`. No rule finds blocking I/O inside a lock; that needs type information, so review it. Leave PMD `AvoidSynchronizedAtMethodLevel` and `AvoidSynchronizedStatement` off for code targeting 24 and later: the first still justifies itself with pinning (stale since 24), and the second fires on every correct volatile double-checked lock.

## `Object.wait()` no longer pins, so replace it for correctness alone (item 81)

Use `CountDownLatch`, `Semaphore`, `BlockingQueue`, `Phaser`, `CompletableFuture` or `ConcurrentHashMap` in place of `wait`, `notify` and `notifyAll`. The case rests on correctness: a missed signal, a spurious wake-up, a `notify` that wakes the wrong waiter. Pinning is not a reason either way on 25: `Object.wait()`, timed and untimed, unmounts the virtual thread since JDK 24. Where legacy `wait` remains, it sits in a loop that re-tests the condition, and `notifyAll` is the safer signal.

```java
import java.util.concurrent.CountDownLatch;

final class Startup {
    private final Object lock = new Object();
    private boolean ready;

    // avoid: hand-rolled condition wait
    void awaitReadyOld() throws InterruptedException {
        synchronized (lock) {
            while (!ready) lock.wait();
        }
    }

    void markReadyOld() {
        synchronized (lock) { ready = true; lock.notifyAll(); }
    }

    // prefer: a latch states the condition and cannot miss the signal
    private final CountDownLatch readyLatch = new CountDownLatch(1);
    void awaitReady() throws InterruptedException { readyLatch.await(); }
    void markReady() { readyLatch.countDown(); }
}
```

Enforcement: `wait-notify` (any `wait(...)`, `notify()` or `notifyAll()`, qualified or not; false positives are library code implementing a primitive, or a method of your own with that exact name). Error Prone `WaitNotInLoop`, `ThreadJoinLoop`; PMD `UseNotifyAllInsteadOfNotify`; SpotBugs `WA_NOT_IN_LOOP`, `NN_NAKED_NOTIFY`, `UW_UNCOND_WAIT`.

## Record the thread-safety level in the class doc; `-Xlint:this-escape` guards publication (item 82)

The class doc states which of these holds: instances are immutable; any thread may call any method with no outside locking; compound actions need the caller to hold a named lock; or an instance must stay with one thread. When callers may lock, name the lock. `synchronized` on a method is an implementation detail and says nothing to a reader of the API.

```java
import java.util.ArrayList;
import java.util.List;

/// Append-only ledger of entries.
///
/// Thread safety: thread-safe. Every method locks on this instance, so a
/// caller that needs several calls to act as one can hold the same lock.
final class Ledger {
    private final List<String> entries = new ArrayList<>();

    synchronized void append(String entry) { entries.add(entry); }

    synchronized List<String> snapshot() { return List.copyOf(entries); }
}
```

Enforcement: judgement for the doc itself. Error Prone's `@ThreadSafe` and `@Immutable` annotations make the claim checkable (`ThreadSafe` is an error when an annotated type is not). javac `-Xlint:this-escape` (JDK 21) warns when a constructor leaks `this`, which breaks safe publication.
