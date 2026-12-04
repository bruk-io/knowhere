---
paths:
  - "**/*.java"
---
# Java serialization

Applies when reading or writing Java code that stores or sends objects, reads JSON into a type hierarchy, configures a cache or Redis template, or implements `Serializable`, in a project built for Java 25 (the `<release>`, `maven.compiler.release` or Gradle toolchain says which). Parts of it are wrong on earlier releases.

- Data that crosses a process boundary uses a format with a schema. Java serialization stays only where something already depends on it.
- A framework's serializer is chosen on purpose. A cache, Redis template or session store left on its default may be using Java serialization.
- A record keeps its invariants when deserialised but does not make its component types safe. A stream that must be read still gets an allow-list filter.

How to handle it: Skill(java-practice:serializing-java-data).
