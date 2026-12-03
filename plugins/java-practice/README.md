# java-practice

A Claude Code plugin for writing Java on JDK 25, the current LTS. It revisits the practice in Effective Java (third edition, 2017) for what JDK 25 changed: records, sealed types and pattern switches, virtual threads, scoped values, the foreign function and memory API, and the integrity work in JDK 24 to 26. It cites the book by item number and is written in its own words.

It enforces nothing and ships no hooks. A repository adopts the check configurations in `checks/` into its own build. The plugin's skills and rules guide the judgement no check can make.

## Install

```sh
claude plugin marketplace add bruk-io/knowhere
claude plugin install java-practice@knowhere
```

The same two steps work inside Claude Code as `/plugin marketplace add bruk-io/knowhere` and `/plugin install java-practice@knowhere`. Start a new session afterwards.

## The skills

| Skill | Load it for |
|---|---|
| `designing-java-types` | Classes, records, sealed hierarchies, enums, equality, immutability, factories, nesting |
| `designing-java-apis` | Signatures, generics, `Optional`, argument checks, exceptions, doc comments, dependency injection, reflection |
| `writing-java-method-bodies` | Streams and lambdas, strings, boxing, exact arithmetic, `var`, measuring before optimising |
| `writing-concurrent-java` | Executors and virtual threads, limits on downstream calls, context, locks and pinning, lazy initialisation |
| `serializing-java-data` | Replacing Java serialization, polymorphic JSON, framework serializers, filters, types that stay `Serializable` |
| `managing-java-resources` | Closing what is opened, cleaners and arenas, leaks through long-lived holders, native code through FFM |
| `reviewing-java-code` | A review: the checks first, then the judgement, routed to the skills above |
| `setting-up-java-checks` | Adopting `checks/` into a Maven or Gradle build |
| `installing-rules` | Copying the rules into a project. User-invoked only |

Each skill notes where a framework changes the general advice: Spring, Spring Data, JPA and Hibernate, Jackson, DGS and Mockito.

## The rules

`rules/` holds six short rules, one per skill area, each scoped to `**/*.java`. Each holds only the judgement a check cannot make, applies to projects built for Java 25, and names its skill. Install them into a project: they are wrong in places on earlier releases, so `--user` suits a machine that only works on Java 25. Claude Code does not load a plugin's rules, so they are installed where it does:

```sh
python3 scripts/install                 # <project>/.claude/rules/java-practice/
python3 scripts/install --user          # ~/.claude/rules/java-practice/
```

Inside Claude Code the same thing is `/java-practice:installing-rules`. The options (`--project [DIR]`, `--user`, `--dry-run`, `--force`, `--remove`) work as in the repo-architecture plugin. A copy someone has edited is kept unless `--force` is given.

## The checks

`checks/` is what a repository copies into its build:

| Folder | Holds |
|---|---|
| `ast-grep/` | A rule pack for what the other linters miss, one rule per id the skills cite, each with a test. `ast-grep test` proves them |
| `errorprone/` | The flags, including the checks that are off by default but needed |
| `pmd/` | A ruleset for PMD 7. The target JDK must be 25, or PMD silently skips newer syntax |
| `checkstyle/` | A configuration for Checkstyle |
| `spotbugs/` | An exclude filter for the false positives on JDK 25 syntax |
| `javac/` | The `-Xlint` set |

Each file says why its non-obvious choices were made. `setting-up-java-checks` has the procedure for wiring them into Maven or Gradle.

## Tests

```sh
uv run --with pytest pytest plugins/java-practice/tests
```

`tests/test_checks.py` runs `ast-grep test` for the rule pack. It also runs the Maven project in `tests/linters/`, which applies the shipped configurations to fixtures on JDK 25 and asserts which rules fire, when `JAVA_HOME` points at JDK 25 and `mvn` is on the path. Otherwise it skips that part and says why.
