# Changelog

## 0.1.0

- First version. Skills for designing types and APIs, writing method bodies, concurrent code, serialization and resource handling on JDK 25, a skill for adopting the checks into a Maven or Gradle build, a review skill, and an installer for the rules.
- `checks/` holds the configurations a repository adopts: an ast-grep rule pack with a test per rule, and Error Prone, PMD, Checkstyle, SpotBugs and javac lint settings, each tested on JDK 25 by the Maven project in `tests/linters/`.
- The guidance follows Effective Java (third edition, 2017), revisited for JDK 25. It cites the book by item number and is written in its own words.
