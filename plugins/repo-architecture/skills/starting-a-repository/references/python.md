# Starting a repository in Python

The example this comes from uses Ariadne for GraphQL and uv for everything else.

## Layout

```
/src
  /domain
  /infra
  /presentation
  app.py               the app
/tests
  /unit
  /integration
  /e2e
/tools                 check_config.py
entrypoint
pyproject.toml
```

With several apps, `src/app.py` becomes one folder per app under `src/apps`.

## The entrypoint

`python/entrypoint` in this folder meets the contract as a shell script. Copy it to the repository root and keep it executable. Every command in it was run in the example.

## The check

import-linter reads its contracts from `pyproject.toml`, and `check` runs them after the lint and the type check. A repository with no features needs these two:

```toml
[tool.importlinter]
root_packages = ["domain", "infra", "presentation"]
include_external_packages = true

[[tool.importlinter.contracts]]
name = "Rule 3: platform domain and infra never import each other"
type = "layers"
layers = ["presentation", "domain | infra"]

[[tool.importlinter.contracts]]
name = "Rule 4: pure code performs nothing"
type = "forbidden"
source_modules = ["domain", "infra.course"]
forbidden_modules = ["httpx", "ariadne", "uvicorn"]
```

In the rule 4 contract, `source_modules` lists the pure code: domain, and each module in infra that holds request functions and parsers (`infra.course` here). `forbidden_modules` lists the libraries that perform, so it differs per repository.

## Settings

The app runs every owner's parser and reports every problem at once. Each parser takes the raw environment and raises `ValueError` with a message that names the variable.

```python
def parse_settings(raw: Mapping[str, str]) -> Settings:
    """Run every owner's parser and report every problem at once.

    Raises:
        ValueError: One or more settings are wrong. The message lists all of them.
    """
    problems: list[str] = []

    def parsed[T](parser: Callable[[Mapping[str, str]], T]) -> T | None:
        try:
            return parser(raw)
        except ValueError as problem:
            problems.append(str(problem))
            return None

    http = parsed(parse_http_settings)
    course_card = parsed(parse_course_card_config)
    if http is None or course_card is None:
        raise ValueError("\n".join(problems))
    return Settings(http=http, course_card=course_card)
```

`create_app` calls it before it constructs anything, and `tools/check_config.py` calls it and exits with 1 when it raises. The environment files, secrets and the image are in `settings.md` in this folder, and `python/Dockerfile` is the image.
