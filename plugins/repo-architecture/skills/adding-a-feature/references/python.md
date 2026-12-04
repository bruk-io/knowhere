# Adding a feature in Python

With a `course_card` feature as the example. A path with no folder in front of it is inside `src/features/course_card/`.

| Step | File |
|---|---|
| 1 | `src/features/course_card/` and the code-owners file |
| 2 | `presentation/schema.graphql` |
| 3 | `domain/urgency.py`, `tests/unit/test_urgency.py` |
| 4 | `presentation/card.py` |
| 5 | `domain/config.py` |
| 6 | `presentation/resolvers.py` |
| 7 | `src/app.py` |
| 8 | `tests/integration/test_course_card_graph.py` |
| 9 | the repository root |

```
src/features/course_card/
  domain/          config.py  urgency.py
  presentation/    schema.graphql  card.py  resolvers.py
```

The resolvers are built by a function that takes what they need, and the app calls it.

In `pyproject.toml`, the import-linter contracts written with `features.*` cover a new feature. The layers contract that lists features by name in `containers` does not: add the feature there, or nothing checks that its own domain and infra stay apart.
