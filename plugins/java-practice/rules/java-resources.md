---
paths:
  - "**/*.java"
---
# Java resources

Applies when reading or writing Java code that opens files, sockets, executors, clients or off-heap memory, registers listeners, or calls native code, in a project built for Java 25 (the `<release>`, `maven.compiler.release` or Gradle toolchain says which). Parts of it are wrong on earlier releases.

- Every resource has one owner that closes it, and the owner is visible in the code: the try-with-resources that opened it, or the object whose `close` releases it.
- A cleaner is a backstop behind `close`, never the way a resource is released. Off-heap memory belongs to an `Arena`.
- A registration that outlives its owner is a leak. Whatever registers a listener, cache entry or subscription also removes it.

How to handle them: Skill(java-practice:managing-java-resources).
