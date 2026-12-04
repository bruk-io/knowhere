# Starting a repository in Java

The example this comes from uses Netflix DGS on Spring Boot. Its classes were compiled, its ArchUnit rules were run through a `main` method, and `--check-config` was run through `App.main`. No Gradle build was written, so the build wiring is yours to write. The Spring context has not finished starting: it gets as far as the DGS schema and stops there, because the example has no schema files.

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

`java/entrypoint` in this folder is a sketch of the contract as a shell script. It assumes a Gradle build with one test suite per layer and a jar at `build/libs/app.jar`, and it has not been run. Copy it to the repository root, keep it executable and adjust it to the build you write. `java/Dockerfile` beside it makes the same assumptions.

## The check

ArchUnit holds the rules, and each one ends with its reason so a failure says which rule was broken.

| Rule | What the ArchUnit rule asserts |
|---|---|
| 3 | no class in `..domain..` depends on `..infra..` or `..presentation..` |
| 3 | no class in infra depends on `..domain..` or `..presentation..` |
| 4 | a class in `..domain..` depends on nothing but `..domain..` and `java..` |
| 4 | every field declared in `..domain..` is final |
| 4 | no class in `..domain..` or `..presentation..` reads the clock, makes its own source of randomness, writes to the console or reads the environment |
| 4 | no test class in `..domain..` depends on Mockito, EasyMock or JMockit |
| 5 | a class annotated `@DgsComponent` sits in `..presentation..` |
| 5 | no class outside the app carries `@Configuration`, `@Component` or `@Service` |
| 5 | no class in `..infra..` depends on `org.springframework..` or `com.netflix.graphql..` |

The first rule 4 row lists what domain may use rather than what it may not, because a list of what it may not use misses whatever nobody thought of, such as a logger, Lombok or a generated type.

The last rule 4 row is one condition over each class's accesses, because the clock, randomness, the console and the environment are all in the JDK and the row above lets them through. It fails on `now` on any `java.time` class, `Clock.systemUTC` and `Clock.systemDefaultZone`, `System.currentTimeMillis`, `nanoTime`, `getenv`, `getProperty`, `getProperties`, `out`, `err` and `in`, `Math.random`, `UUID.randomUUID`, `new Random`, `new SecureRandom`, `ThreadLocalRandom.current` and `RandomGenerator.getDefault` or `of`. Calling a `RandomGenerator` that was passed in is allowed, because the caller chose it and a test can pass a seeded one. The test-class row is a second ArchUnit class, importing only the tests with `ImportOption.OnlyIncludeTests`, because every other rule imports only the main classes. A mock in a domain test means something that performs is still inside domain, so the build says so instead of a reviewer. ArchUnit tells test classes from main ones by where they were compiled to, `target/test-classes` or Gradle's `build/classes/java/test`, so a build that writes its classes elsewhere puts the tests into every rule and the test-class rule sees none. These three rows have been written for a service, and run against the Java example under `evals/_fixtures/java`, where each failed on a planted violation and passed without one.

Java is the hardest of the three to keep pure, because the language and Spring both lean the other way. Providers and settings are bound by `@Bean` methods in `AppConfig`. Scanning finds data fetchers and nothing else. A data fetcher carries DGS annotations, and the view class beside it carries none.

## Domain

- A value is a record. A record holds whatever collection it was handed, so its compact constructor copies one in: `items = List.copyOf(items);`.
- A decision is a static method that takes records and plain values and returns a new value.
- The closed set a decision returns is a sealed interface whose cases are records. An outcome the business expects, an unsupported status for example, is one of the cases and carries what the caller needs to act on it.
- Presentation acts on the result with a `switch` over the sealed interface and no `default` branch, so a new case fails the build until every caller handles it.
- A broken invariant throws, as Java does elsewhere. There is no `Result` or `Either` wrapper.
- An amount of money is a `long` in the smallest unit or a `BigDecimal` with its rounding mode named, never an `int` or a `double`.

## Keeping Spring to presentation and the app

Spring and DGS belong to two places: the app, which binds and starts, and the data fetchers in presentation. Domain and infra are plain Java. The first rule 4 row already fails any domain import from Spring, Jakarta, Jackson or DGS, because domain may depend on nothing but itself and `java..`. The last rule 5 row fails any infra dependency on Spring or DGS. That row was run against the Java example, where it failed on a planted `Environment` and DGS reference in infra and passed without them. The rest of this section has not been run.

- Nothing in domain is a bean. A decision is a static method and a value is a record, so there is nothing to inject. When a decision needs a policy chosen at runtime, `AppConfig` builds it in a `@Bean` method and the data fetcher passes it in as a value.
- Infra is constructed, not scanned. A provider takes its settings and clients through its constructor, and `AppConfig` builds it in a `@Bean` method, as it builds `JdkHttpProvider`. Infra never reads `Environment` or `@Value`.
- Infra declares its settings as a plain record with no annotations. Its compact constructor holds the defaults and the checks. The app binds it with Spring's `Binder`, as the next section shows, so infra has no factory that knows Spring.
- Infra reaches a source with the JDK and plain libraries: `java.net.http`, JDBC through a `DataSource` the app builds, a vendor SDK, Jackson to parse. Spring Data repositories and container-managed JPA need Spring to run, so they are out.
- A transaction is orchestration, so `@Transactional` goes on the data fetcher method that sequences the infra calls. Spring binds the transaction's connection to the thread, and plain JDBC in infra only sees it when the app wraps the `DataSource` it hands out in Spring's `TransactionAwareDataSourceProxy`. Spring applies `@Transactional` through a proxy, so when one method of the data fetcher calls another of its own, the transaction is skipped.
- Validation is the record's compact constructor throwing, not Jakarta `@NotNull` or `@Size` on its components. The invariant then holds wherever the record is built, with no validator running.
- When the graph names a field differently from the record, a view class in presentation shapes it. Jackson and DGS annotations never go on a domain record.

A Gradle build can make the first rule 4 row and the last rule 5 row compile errors: domain and infra become projects of their own, and neither depends on Spring or DGS, so an import from either does not compile. The ArchUnit rules stay, because the purity row catches calls the compiler allows, such as reading the clock. This has not been tried, because the example has no Gradle build.

## Settings

A setting's owner declares it as a plain record whose compact constructor holds the defaults and the checks, so infra and features need no Spring to own their settings:

```java
public record HttpSettings(Map<String, URI> targets, Duration timeout) {
    public HttpSettings {
        targets = targets == null ? Map.of() : Map.copyOf(targets);
        URI courses = targets.get("courses");
        if (courses == null || !courses.isAbsolute() || courses.getHost() == null) {
            throw new IllegalArgumentException("http.targets.courses is not an absolute address: " + courses);
        }
        timeout = timeout == null ? Duration.ofSeconds(5) : timeout;
    }
}
```

Left to itself, Spring builds one bean at a time and stops at the first setting that will not bind. One record in the app's package binds every owner's record with Spring Boot's `Binder` instead, so every problem is reported at once. The binder converts values such as `30s` to a `Duration` and maps `HTTP_TARGETS_COURSES` to `http.targets.courses` the way Spring does. `bindOrCreate` runs the constructor even when no setting under the prefix is present, so a missing setting reaches the record's own check. The converter is lenient: it turns `not-a-url` into a relative `URI` and encodes a space rather than refusing it, so a record checks the addresses it needs are absolute and have a host.

```java
record Settings(HttpSettings http, CourseCardConfig courseCard) {
    static Settings bind(Binder binder) {
        var problems = new ArrayList<String>();
        var http = bound(binder, "http", HttpSettings.class, problems);
        var courseCard = bound(binder, "course-card", CourseCardConfig.class, problems);
        if (!problems.isEmpty()) {
            throw new IllegalArgumentException(String.join("\n", problems));
        }
        return new Settings(http, courseCard);
    }

    private static <T> T bound(Binder binder, String prefix, Class<T> type, List<String> problems) {
        try {
            return binder.bindOrCreate(prefix, type);
        } catch (RuntimeException problem) {
            Throwable cause = problem;
            while (cause.getCause() != null) {
                cause = cause.getCause();
            }
            problems.add(prefix + ": " + cause.getMessage());
            return null;
        }
    }
}
```

`App.main` binds from the environment alone before Spring starts, prints the problems and exits with 1, and stops after `configuration ok` when `--check-config` is among the arguments:

```java
public static void main(String[] args) {
    try {
        Settings.bind(Binder.get(new StandardEnvironment()));
    } catch (IllegalArgumentException problems) {
        System.err.println(problems.getMessage());
        System.exit(1);
    }
    if (List.of(args).contains("--check-config")) {
        System.out.println("configuration ok");
        return;
    }
    SpringApplication.run(App.class, args);
}
```

`AppConfig` has one `@Bean` that returns `Settings.bind(Binder.get(env))`, and the other `@Bean` methods take that record and hand out its parts. The two bindings agree because the environment is the only source. The binder reads `HTTP_TARGETS_COURSES` as `http.targets.courses` without help, so `application.properties` holds none of the repository's own settings, and the example has none.

The example's `App`, `AppConfig`, `Settings` and `HttpSettings` were run on JDK 25 against Spring Boot 4. `--check-config` printed `configuration ok` with both targets set, printed both problems and exited 1 with one target missing and the other not an address, and caught an address with a space. `AppConfig` bound the same settings in a Spring context and built `JdkHttpProvider` from them. The `Duration` default and the `CourseCardConfig` part were run in a separate program, not in the example.

The environment files, secrets and the image are in `settings.md` in this folder.
