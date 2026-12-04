---
description: Adopts this plugin's tested check configurations (javac lint, Error Prone, PMD, Checkstyle, SpotBugs and an ast-grep rule pack, in its checks/ folder) into a Java repository's own Maven or Gradle build, verifies the wiring with scripts/verify-adoption, and debugs them. Load this before setting up, changing, upgrading or debugging linting or static analysis for a Java project, or advising on it, even for one tool. Without it Claude leaves PMD below language level 25 so it silently skips files with `_`, `///` or compact source files, runs the PMD and Checkstyle that Maven and Gradle bundle (PMD 6 or 7.17, Checkstyle 9.3), forgets Error Prone's --add-exports flags or splits its flags out of the -Xplugin argument, turns on Checkstyle's Javadoc checks although Checkstyle does not read `///` comments, re-enables the stale PMD synchronized rules, and drops a check to get a green build.
allowed-tools:
  - Bash(python3 "${CLAUDE_PLUGIN_ROOT}/scripts/verify-adoption" *)
---

# Setting up Java checks

The plugin's `checks/` folder holds configurations tested on JDK 25 by its own Maven project (`tests/linters`), which fails when a tool or a configuration stops behaving as recorded. The plugin enforces nothing: the repository copies the files into its own build and runs them there.

| Folder | Holds | Read by |
|---|---|---|
| `checks/javac/javac.properties` | `javac.lint`, the `-Xlint` option | the compiler, as one argument |
| `checks/errorprone/errorprone.properties` | `errorprone.flags`, the text after `-Xplugin:ErrorProne` | the compiler |
| `checks/errorprone/jvm.config` | the `--add-exports`/`--add-opens` lines Error Prone needs | Maven's JVM (`.mvn/jvm.config`) |
| `checks/pmd/ruleset.xml` | PMD 7 ruleset | PMD 7.30.0 |
| `checks/checkstyle/checkstyle.xml` | Checkstyle checks (not a format style) | Checkstyle 14.5.0 |
| `checks/spotbugs/exclude.xml` | false positives from javac-generated code | SpotBugs 4.10.5 |
| `checks/ast-grep/` | 56 rules, their tests and snapshots | ast-grep 0.51 |

Every file says in comments why each choice was made. Read them before changing one.

## Adopting

1. Confirm the build compiles with `--release 25` (or `maven.compiler.release`/toolchain 25). Note which linters already run and with which configuration.
2. Copy the whole folder into the repository, for example to `config/checks/`: `cp -r "${CLAUDE_PLUGIN_ROOT}/checks" config/checks`. Never point the build at the plugin's own folder; it moves between plugin versions and machines.
3. Wire each tool into the build with [references/maven.md](references/maven.md) or [references/gradle.md](references/gradle.md), which pin the tested versions.
   - Where the repository already configures a tool, merge into its file instead of running a second configuration: copy the shipped rules or modules into it with their comments, and keep the repository's own style checks.
   - Where the repository's file enables something the shipped file leaves out on purpose (each file lists them with the reason), raise it with the owner rather than deleting it silently.
4. Check the wiring: `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/verify-adoption" <project-dir>`. It prints one problem per line with the reason: PMD language level, PMD and Checkstyle versions, Error Prone's arguments and JVM options, the SpotBugs filter, and left-out rules added back. Fix every line until it exits 0. It reads Gradle files as text, so a value computed in code is not seen: check those by hand.
5. Run the build once with failures switched off (each reference says how) and read the findings.
   - Fix a finding when the rule's reason applies to the code.
   - Suppress one finding at the narrowest element, with the reason in a comment, when the code is right for a reason the rule cannot see (a framework requirement, a measured exception): `@SuppressWarnings("PMD.RuleName")`, `@SuppressWarnings("checkstyle:check")`, `@SuppressWarnings("ErrorProneCheck")`, `// ast-grep-ignore: rule-id`.
   - Take a rule out of the repository's copy only when it is wrong for the whole codebase, with a comment saying why. Never remove one to get a green build.
6. Switch failures back on, then add the ast-grep pack to CI: `ast-grep scan --config config/checks/ast-grep/sgconfig.yml src`. Its findings do not fail a build.
   - Promote a `warning` rule with `--error=<id>` once its findings are fixed and the team agrees new ones should block.
   - Leave `hint` rules as hints: each note says what it wrongly matches, so a hit needs a reader. Promote one only in a codebase where its known false positives cannot occur.

## What the script does not cover

- **SpotBugs filter and debug information.** The filter drops dead stores to the unnamed slots javac makes for `var _` and record patterns. It relies on debug information (`-g`, the default); a build compiled without it would lose real dead stores too.
- **Compact source files** (JEP 512) trip Error Prone `DefaultPackage`. Keep them out of the build's source roots.
- **Severities and gates.** Whether a tool fails the build (Checkstyle `violationSeverity`, Gradle `maxWarnings`, `ignoreFailures`) is the adoption stage's choice; the references show the final settings.

## Changing or debugging a check

- Run `verify-adoption` first: most broken setups are a wiring problem it names.
- A tool reports nothing on a file: look for parse or processing errors in its report before anything else (PMD's `<error>` entries, Checkstyle exceptions, SpotBugs `missingClasses`). Silence on an unparsed file proves nothing.
- A rule fires where the notes say it should not, or not where they say it should: the per-rule comments in the configuration and the rows in the plugin's `tests/linters/expected.tsv` record what each tool does on JDK 25.
- A native method anywhere in a file switches Error Prone `UnusedVariable` off for that file (observed on 2.53.0).
- When changing a shipped configuration in the plugin itself, run its tests (`tests/test_checks.py`, with JDK 25 in `JAVA_HOME` for the Maven project) and record the reason in the file's comments. Tool versions live in `VERSIONS` in `scripts/verify-adoption`; `tests/test_verify_adoption.py` fails until the references and `tests/linters/pom.xml` match it. Update an expected row only to record a deliberate change, never to get a pass.
