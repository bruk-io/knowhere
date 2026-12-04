# Introducing features in Python

import-linter reads its contracts from `pyproject.toml`. Add `features` to `root_packages`, keep the contracts the repository already has, and add these:

```toml
[tool.importlinter]
root_packages = ["domain", "infra", "presentation", "features"]
include_external_packages = true

[[tool.importlinter.contracts]]
name = "Rule 1: no feature imports a peer"
type = "independence"
modules = ["features.*"]

[[tool.importlinter.contracts]]
name = "Rule 1: the platform never imports a feature"
type = "forbidden"
source_modules = ["domain", "infra", "presentation"]
forbidden_modules = ["features"]

[[tool.importlinter.contracts]]
name = "Rule 3: the same inside a feature"
type = "layers"
layers = ["presentation", "(domain) | (infra)"]
containers = ["features.course_card", "features.bookmarks"]

[[tool.importlinter.contracts]]
name = "Rule 3: a feature's domain imports only domain"
type = "forbidden"
source_modules = ["features.*.domain"]
forbidden_modules = ["infra", "presentation"]

[[tool.importlinter.contracts]]
name = "Rule 3: a feature's infra imports only infra"
type = "forbidden"
source_modules = ["features.*.infra"]
forbidden_modules = ["domain", "presentation"]
```

The layers contract lists each feature by name in `containers`, so it gains a line with every feature. The others use `features.*` and need no change. Add `features.*.domain` and `features.*.infra` to `source_modules` in the contract that keeps pure code from performing.

import-linter needs a Python module under `src/features/` before `features` can be a root package. With an empty folder it stops with `Module 'features' does not exist`. Until the first feature exists, a module that holds only a docstring is enough (`src/features/about.py`, say), and the contracts written with `features.*` hold.

Package the features folder the way the rest of the repository is packaged. Where no folder has an `__init__.py`, `src/features/` gets none either: with one, import-linter no longer sees a feature folder that lacks its own, and every contract is reported as kept without having checked it. Breaking each rule on purpose is what shows this, so do that with two throwaway features laid out like the real ones will be.

In the example with two features, every contract held. Each of the first two was reported as broken once the import it forbids was added.
