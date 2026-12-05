# Changelog

## 0.2.0

- `designing-java-types` covers checking a record's invariants in its compact constructor rather than with Jakarta Bean Validation annotations on its components (item 49), from the Java practice repo-architecture used to carry.
- Renamed from java-practice to java-idioms, one of a family of per-language idioms plugins. Installed rules now land in `rules/java-idioms/`; remove an old `rules/java-practice/` copy with the old plugin's `--remove`, or delete it by hand.

## 0.1.0

- First version. Skills for designing types and APIs, writing method bodies, concurrent code, serialization and resource handling on JDK 25, a skill for adopting the checks into a Maven or Gradle build, a review skill, and an installer for the rules.
- `checks/` holds the configurations a repository adopts: an ast-grep rule pack with a test per rule, and Error Prone, PMD, Checkstyle, SpotBugs and javac lint settings, each tested on JDK 25 by the Maven project in `tests/linters/`.
- The guidance follows Effective Java (third edition, 2017), revisited for JDK 25. It cites the book by item number and is written in its own words.
