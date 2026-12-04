---
paths:
  - "**/*.java"
---
# Java APIs

Applies when reading or writing a Java method signature, public API, exception or doc comment in a project built for Java 25 (the `<release>`, `maven.compiler.release` or Gradle toolchain says which). Parts of it are wrong on earlier releases.

- A dependency that reaches the outside world, or that a test would replace, arrives through the constructor. Values and collections may still be built inside.
- Defensive copies stop at framework-managed state: a Hibernate entity's collections stay the framework's own.
- An exception's type says who can act on it. The caller gets one it can handle, translated from the lower layer.

How to shape them: Skill(java-practice:designing-java-apis).
