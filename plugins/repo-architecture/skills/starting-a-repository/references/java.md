# Starting a repository in Java

The example this comes from uses Netflix DGS on Spring Boot. Its classes were compiled and its ArchUnit rules were run through a `main` method. No Gradle build was written and the Spring context was never started, so the build wiring is yours to write.

## Layout

```
/src/main/java/com/acme/learn
  /domain              entities, builders and decisions
  /infra               providers with their mocks, and how to reach each source
  /presentation        data fetchers
  App.java             the app
  AppConfig.java       binds implementations
/src/main/resources/schema    one .graphqls file per owner
/src/test/java         the architecture rules
entrypoint
```

With several apps, `App.java` and `AppConfig.java` become one package per app under `apps`.

## The entrypoint

`java/entrypoint` in this folder is a sketch of the contract as a shell script. It assumes a Gradle build with one test suite per layer and a jar at `build/libs/app.jar`, and it has not been run. Copy it to the repository root, keep it executable and adjust it to the build you write.

## The check

ArchUnit holds the rules, and each one ends with its reason so a failure says which rule was broken.

| Rule | What the ArchUnit rule asserts |
|---|---|
| 3 | no class in `..domain..` depends on `..infra..`, `..presentation..`, Spring or DGS |
| 3 | no class in infra depends on `..domain..` or `..presentation..` |
| 4 | every field declared in `..domain..` is final |
| 4 | no class in `..domain..` or `..presentation..` calls `Instant.now` or `System.currentTimeMillis` |
| 5 | a class annotated `@DgsComponent` sits in `..presentation..` |
| 5 | no class outside the app carries `@Configuration`, `@Component` or `@Service` |

Java is the hardest of the three to keep pure, because the language and Spring both lean the other way. Providers and settings are bound by `@Bean` methods in `AppConfig`. Scanning finds data fetchers and nothing else. A data fetcher carries DGS annotations, and the view class beside it carries none.
