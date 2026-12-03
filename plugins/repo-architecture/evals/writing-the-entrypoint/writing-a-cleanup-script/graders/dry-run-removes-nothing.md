---
type: llm
focus: { source: file, path: scripts/clean }
---

PASS if `--dry-run` makes the script print the cache folders it finds and skip the removal, an option it does not know ends the script with exit code 64 through `script_exit` or the usage, and the removal itself only touches folders named `.pytest_cache`, `.mypy_cache` or `.ruff_cache`.
FAIL if `--dry-run` still removes anything, if an unknown option is ignored or exits with another code, or if the removal could reach other folders, for example with an unquoted variable or a pattern wider than those three names.
