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
