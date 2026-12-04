# What still pins a virtual thread on JDK 25

Supports items 79, 80 and 83. A pinned virtual thread blocks while holding its carrier, so the carrier cannot run other virtual threads. JEP 491 (JDK 24) removed the common cases; the ones left all have a native or VM frame between the virtual thread's entry and the blocking call.

## Measured on JDK 25 (JFR `jdk.VirtualThreadPinned`, threshold 0 ms)

| Blocking inside | Pins on 25? | `pinnedReason` |
|---|---|---|
| `synchronized` block or method (sleep, `BlockingQueue.take`) | no | |
| `Object.wait()`, timed or untimed | no | |
| holding, or waiting for, a `ReentrantLock` | no | |
| a static initialiser (`<clinit>`) | yes | `VM call to <class>.<clinit> on stack` |
| class loading started by the JVM: `Class.forName(name, true, loader)` or implicit resolution reaching a loader whose `findClass` blocks | yes | `Freeze or preempt failed (2)` |
| a direct Java call to `loader.loadClass(name)` | no | |
| an FFM upcall (a Java callback called from native code) | yes | `Native or VM frame on stack` |

"No" in the table answers only whether the carrier is pinned. It does not make blocking under a lock acceptable: a lock of either kind is still held only for the state change (see [shared-state-and-locks.md](shared-state-and-locks.md)).

Unverified: JNI upcalls have the same shape as FFM upcalls and are expected to pin; not tested. A secondary source reports local file I/O on Linux as holding the carrier; not tested. Other residual cases (a `Class.forName` that waits on another thread's class-initialisation lock, `MethodHandle` linkage) were not tested either.

## Practice

- Keep static initialisers non-blocking: no network or file waits, no waiting on other threads. This is also a correctness rule: class-initialisation cycles deadlock (Error Prone `ClassInitializationDeadlock`).
- Do not block in a class loader's `findClass`, or in an FFM or JNI upcall.
- Do not rewrite `synchronized` to `ReentrantLock` for pinning on 24 and later. Either lock is still held only for the state change.
- A holder-class lazy value (see [lazy-initialisation.md](lazy-initialisation.md)) is built inside `<clinit>`, so it must not block either. If building the value blocks, use the volatile double-checked form, whose blocking happens in ordinary Java code.

```java
public final class ClinitPin {
    static final class Config {
        static final String VALUE = load();          // runs inside <clinit>
        static String load() {
            try { Thread.sleep(300); }                // stands in for a network or file wait
            catch (InterruptedException e) { Thread.currentThread().interrupt(); }
            return "loaded";
        }
    }

    public static void main(String[] args) throws Exception {
        Thread.ofVirtual().start(() -> System.out.println(Config.VALUE)).join();
    }
}
```

## `-Djdk.tracePinnedThreads` does nothing on 25: use JFR

`-Djdk.tracePinnedThreads` is ignored on JDK 25: no error and no output. Use JFR. Set the threshold to 0 ms in tests; the event's documented default is 20 ms (Unverified: the default was read from the docs, not measured).

```sh
java -XX:StartFlightRecording:filename=pin.jfr,jdk.VirtualThreadPinned#enabled=true,jdk.VirtualThreadPinned#threshold=0ms ClinitPin.java
jfr print --events jdk.VirtualThreadPinned pin.jfr
```

On JDK 25 the example above records one event of 300 ms with `pinnedReason = "VM call to ClinitPin$Config.<clinit> on stack"`. Add `--stack-depth 30` to `jfr print` to see past the first five frames. Do not add `settings=none` to the recording: JFR then rejects the `#enabled` and `#threshold` options and records nothing, which looks like a clean result.

## Enforcement

- `blocking-in-static-initialiser` (heuristic hint): known blocking calls in a `static {}` block or a static field initialiser. It matches code shape, so blocking reached through a helper method, or through a call it does not know, is missed: it does not flag the example above, where the sleep sits in `load()`. Review the initialisers it cannot see.
- No check finds blocking in a class loader's `findClass` or in an upcall target; review those by hand.
- In tests that exercise virtual threads, record `jdk.VirtualThreadPinned` with a 0 ms threshold and fail on any event.
