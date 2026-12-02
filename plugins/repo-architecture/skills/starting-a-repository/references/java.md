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
| 3 | no class in `..domain..` depends on `..infra..`, `..presentation..`, Spring or DGS |
| 3 | no class in infra depends on `..domain..` or `..presentation..` |
| 4 | every field declared in `..domain..` is final |
| 4 | no class in `..domain..` or `..presentation..` calls `Instant.now` or `System.currentTimeMillis` |
| 5 | a class annotated `@DgsComponent` sits in `..presentation..` |
| 5 | no class outside the app carries `@Configuration`, `@Component` or `@Service` |

Java is the hardest of the three to keep pure, because the language and Spring both lean the other way. Providers and settings are bound by `@Bean` methods in `AppConfig`. Scanning finds data fetchers and nothing else. A data fetcher carries DGS annotations, and the view class beside it carries none.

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
