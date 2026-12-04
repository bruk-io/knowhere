# Adding a feature in Go

With a `coursecard` feature as the example. A path with no folder in front of it is inside `internal/features/coursecard/`.

| Step | File |
|---|---|
| 1 | `internal/features/coursecard/` and the code-owners file |
| 2 | `graph/course_card.graphqls` |
| 3 | `urgency.go`, `urgency_test.go` |
| 4 | `presentation/card.go` |
| 5 | `config.go` |
| 6 | `graph/course_card.resolvers.go` |
| 7 | `main.go` |
| 8 | `graph/resolvers_test.go` |
| 9 | the repository root |

```
internal/features/coursecard/
  config.go  urgency.go
  presentation/    card.go
graph/
  course_card.graphqls  course_card.resolvers.go
```

The feature's package is its domain, with `presentation` beneath it. The schema and the resolver go in the `graph` package, one file per owner, and the resolver reads its providers and settings from the resolver root that `main.go` fills.
