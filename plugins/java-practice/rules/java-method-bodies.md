---
paths:
  - "**/*.java"
---
# Java method bodies

Applies when reading or writing the body of a Java method in a project built for Java 25 (the `<release>`, `maven.compiler.release` or Gradle toolchain says which). Parts of it are wrong on earlier releases.

- A change made for speed comes with a measurement from JFR or JMH. Clear code is the default until one exists.
- A stream's result comes from its terminal operation. When the order of side effects matters, a loop states it better than a pipeline.
- `Stream.toList()`, `Collectors.toUnmodifiableList()` and a mutable collector differ on nulls and mutation, so pick the one the caller's use needs.
- An exact quantity such as money stays `BigDecimal` or integer minor units end to end, parsing and formatting included.

How to write them: Skill(java-practice:writing-java-method-bodies).
