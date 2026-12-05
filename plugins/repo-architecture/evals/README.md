# Evals

Cases for `claude plugin eval`, one folder per skill (`evals/<skill>/<case>/`), in the same layout as the `claudecode-authoring` plugin's. Each case is tagged with its skill and with one of:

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

`_fixtures/java` is the same service in Java with Netflix DGS on Spring Boot, without features, and with an enrolment mutation in place of bookmarks. `_scaffold/java-repo.sh` copies it in. Its rules are `src/test/java/com/acme/learn/ArchitectureCheck.java` and `DomainTestsCheck.java`, the ones the Java reference describes. It has no build file, as the reference has none; with a throwaway Maven build on 2026-12-02 it compiled, its twelve tests passed, and a planted clock read in domain, a `@Component` in infra and a Mockito import in a domain test each failed the rule meant to catch it.

One case, `placing-java-time-reaches-domain-as-a-value`, uses it. It has not been run yet, so its `capability` tag is a guess. Nothing here exercises the Go reference.

A run that changes nothing passes every grader that checks for something's absence, so the untouched Java example scores 0.57 on its case. Read a score next to the graders that need a change.

## Code or judgement

- Where a file ended up, what it imports and what it contains are graded by code (`file_exists`, `regex`).
- Whether the skill loaded is graded by code (`tool_used`), as an indicator and not as part of the score.
- Only reasoning is graded by a judge: what a review said, whether the reply gave the reason, whether a decision sits in a pure function. Each judge has a PASS and a FAIL condition.

## What is not covered

- The rules. A plugin's rules are not loaded until `scripts/install` copies them into a project, and no case installs them.
- `installing-rules`. It is typed by the user and runs a script, which `tests/test_install.py` covers.

Results go to `evals/results/`, which is not committed.
