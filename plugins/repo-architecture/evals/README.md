# Evals

Cases for `claude plugin eval`, one folder per skill (`evals/<skill>/<case>/`), in the same layout as the `authoring-kit` plugin's. Each case is tagged with its skill and with one of:

- `capability` - plain Claude gets it wrong without the plugin. These measure what the skill adds.
- `regression` - plain Claude already gets it right. These catch the skill making things worse.

The tags come from a first pass with one run per arm, so re-tag a case when a fuller run disagrees.

Run from the plugin root. Every case but one starts from an example repository, so `--scaffold` is always needed:

```
claude plugin eval . --scaffold --allow-tools Write Edit Bash -j 4        # everything
claude plugin eval . --scaffold --tag placing-code --allow-tools Write Edit -j 4
claude plugin eval . --scaffold --tag capability --allow-tools Write Edit Bash -j 4
```

Only `starting-a-python-service` needs `Bash`, because it copies the templates and keeps them executable. In the other cases Claude cannot run commands, so it cannot run the repository's check, and the graders read the files it left.

## The example repository

`_fixtures/python` is a small GraphQL service about courses, laid out as domain, infra and presentation with two features. Its check and its tests pass. `_scaffold/python-repo.sh` copies it into the workspace, and with the argument `three-parts` it takes the features out again, which leaves the same service the way a single team would have it. A case that needs something planted keeps those files in its own `files/` folder, and its `scaffold.sh` lays them over the copy.

The examples are Python only. Nothing here exercises the Go or Java references.

## Code or judgement

- Where a file ended up, what it imports and what it contains are graded by code (`file_exists`, `regex`).
- Whether the skill loaded is graded by code (`tool_used`), as an indicator and not as part of the score.
- Only reasoning is graded by a judge: what a review said, whether the reply gave the reason, whether a decision sits in a pure function. Each judge has a PASS and a FAIL condition.

## What is not covered

- The rules. A plugin's rules are not loaded until `scripts/install` copies them into a project, and no case installs them.
- `installing-rules`. It is typed by the user and runs a script, which `tests/test_install.py` covers.

Results go to `evals/results/`, which is not committed.
