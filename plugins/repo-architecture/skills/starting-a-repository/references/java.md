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

## Settings

Left to itself, Spring builds one bean at a time and stops at the first setting that will not parse. One record in the app's package runs every owner's parser instead, so every problem is reported at once.

```java
record Settings(HttpSettings http, CourseCardConfig courseCard) {
    static Settings parse(UnaryOperator<String> lookup) {
        var problems = new ArrayList<String>();
        var http = parsed(() -> HttpSettings.parse(lookup), problems);
        var courseCard = parsed(() -> CourseCardConfig.parse(lookup), problems);
        if (!problems.isEmpty()) {
            throw new IllegalArgumentException(String.join("\n", problems));
        }
        return new Settings(http, courseCard);
    }

    static String fromEnvironment(String name) {
        return System.getenv(name.toUpperCase().replace('.', '_'));
    }

    private static <T> T parsed(Supplier<T> parser, List<String> problems) {
        try {
            return parser.get();
        } catch (IllegalArgumentException problem) {
            problems.add(problem.getMessage());
            return null;
        }
    }
}
```

`App.main` calls it before Spring starts, prints the problems and exits with 1, and stops after `configuration ok` when `--check-config` is among the arguments:

```java
public static void main(String[] args) {
    try {
        Settings.parse(Settings::fromEnvironment);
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

`AppConfig` has one `@Bean` that returns `Settings.parse(env::getProperty)`, and the other `@Bean` methods take that record and hand out its parts. A parser looks a setting up by its property name, such as `http.targets.courses`, and `fromEnvironment` maps that to `HTTP_TARGETS_COURSES` the way Spring does.

The environment files, secrets and the image are in `settings.md` in this folder.
