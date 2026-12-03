---
paths:
  - "**/*.java"
---
# Java types

Applies when reading or writing a Java class, record, enum, interface or type hierarchy in a project built for Java 25 (the `<release>`, `maven.compiler.release` or Gradle toolchain says which). Parts of it are wrong on earlier releases.

- A type a library publishes and must keep evolving stays a class. Adding a record component breaks every caller and every record pattern over it.
- A switch over an enum or sealed type compiled in the same build has no `default`. One over a type from the JDK, another build or a dependency that can change without recompiling keeps a `default` that decides what an unknown value means.
- A JPA entity's equality uses an immutable natural key. With only a generated id, `hashCode` returns a constant.

How to shape them: Skill(java-practice:designing-java-types).
