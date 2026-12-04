---
paths:
  - "**/*.java"
---
# Java concurrency

Applies when reading or writing Java code that starts threads, submits tasks, shares mutable state or sizes a pool, in a project built for Java 25 (the `<release>`, `maven.compiler.release` or Gradle toolchain says which). Parts of it are wrong on earlier releases.

- Virtual threads are for work that blocks. CPU-bound work runs on a bounded platform pool, because a virtual thread that never blocks holds its carrier.
- Moving blocking work onto virtual threads removes the cap a fixed pool gave. Every downstream service or database the work calls gets an explicit limit.
- Context reaches a submitted task as a value it is given. A `ScopedValue` bound by the caller is unbound inside an executor task.
- A static initialiser or class loader does no blocking work, because it still pins a virtual thread.
- Pinning is no longer a reason to replace `synchronized` with `ReentrantLock`. Any lock is still held only for the state change.

How to write it: Skill(java-practice:writing-concurrent-java).
