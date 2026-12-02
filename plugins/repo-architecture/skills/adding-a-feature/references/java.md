# Adding a feature in Java

With a `coursecard` feature as the example. A path with no folder in front of it is inside the `features/coursecard/` package.

| Step | File |
|---|---|
| 1 | `features/coursecard/` and the code-owners file |
| 2 | `src/main/resources/schema/course-card.graphqls` |
| 3 | `domain/Urgency.java` |
| 4 | `presentation/CourseCardView.java` |
| 5 | `domain/CourseCardConfig.java` |
| 6 | `presentation/CourseCardDataFetcher.java` |
| 7 | `AppConfig.java` |
| 8 | under `src/test/java`, in the same package |
| 9 | the repository root |

```
features/coursecard/
  domain/          CourseCardConfig.java  Urgency.java
  presentation/    CourseCard.java  CourseCardView.java  CourseCardDataFetcher.java
```

Scanning finds the data fetcher and nothing else. The settings are bound by a `@Bean` method in `AppConfig`, and no class in the feature carries `@Component`, `@Service` or `@Configuration`.
