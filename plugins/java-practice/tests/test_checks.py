"""The check configurations in checks/: the ast-grep rule pack and the linter files.

`ast-grep test` proves each rule still matches its invalid cases, at the places its
snapshots record, and nothing in its valid cases. The Maven project in tests/linters runs
javac, Error Prone, PMD, Checkstyle and SpotBugs with the shipped files over its fixtures
and fails on any difference from tests/linters/expected.tsv. It needs JDK 25 in JAVA_HOME
and Maven, takes a few minutes, and is skipped with the reason when either is missing.
The other tests read the files and need no tools.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
CHECKS = ROOT / "checks"
PACK = CHECKS / "ast-grep"
LINTERS = Path(__file__).resolve().parent / "linters"
RULES = sorted((PACK / "rules").glob("*.yml"))
RULE_TESTS = sorted((PACK / "rule-tests").glob("*-test.yml"))


def top_level(text: str, key: str) -> str | None:
    """Read one top-level key of a rule file: a one-line value, or an indented `|` block."""
    lines = text.splitlines()
    for index, line in enumerate(lines):
        if line.startswith(key + ":"):
            value = line[len(key) + 1 :].strip()
            if value != "|":
                return value.strip("'\"")
            block = []
            for following in lines[index + 1 :]:
                if following and not following.startswith(" "):
                    break
                block.append(following.strip())
            return "\n".join(block).strip()
    return None


def rule(path: Path) -> dict[str, str | None]:
    text = path.read_text()
    return {key: top_level(text, key) for key in ("id", "language", "severity", "message", "note")}


# ---- ast-grep rule pack ----


def test_the_pack_has_the_sketch_rules_and_the_audit_rules() -> None:
    """52 rules from the research sketches, and four added after the plugin's audit."""
    added = {"final-on-proxied-type", "optional-field-or-parameter", "scoped-value-read-in-task", "blocking-in-static-initialiser"}
    assert len(RULES) == 56 and added <= {path.stem for path in RULES}


def test_every_rule_is_named_by_its_id() -> None:
    for path in RULES:
        assert rule(path)["id"] == path.stem, path.name
        assert rule(path)["language"] == "java", path.name


def test_every_rule_has_a_test_file_and_every_test_file_a_rule() -> None:
    assert {path.stem for path in RULES} == {path.name.removesuffix("-test.yml") for path in RULE_TESTS}
    for path in RULE_TESTS:
        assert top_level(path.read_text(), "id") == path.name.removesuffix("-test.yml"), path.name


def test_every_rule_test_has_valid_and_invalid_cases() -> None:
    for path in RULE_TESTS:
        text = path.read_text()
        assert re.search(r"^valid:\n  - \|", text, re.M), path.name
        assert re.search(r"^invalid:\n  - \|", text, re.M), path.name


def test_every_rule_has_a_message_and_a_note_citing_an_item() -> None:
    for path in RULES:
        fields = rule(path)
        assert fields["message"], path.name
        assert fields["note"], path.name
        assert re.search(r"\(Effective Java, items? \d+( and \d+)?\)$", fields["note"] or ""), path.name


def test_severity_says_whether_a_rule_is_tested_or_a_heuristic() -> None:
    """A heuristic is a hint and its note names what it wrongly matches; the rest warn."""
    for path in RULES:
        fields = rule(path)
        heuristic = path.read_text().startswith("# Heuristic:")
        assert fields["severity"] == ("hint" if heuristic else "warning"), path.name
        assert ("Wrongly matches" in (fields["note"] or "")) == heuristic, path.name
        if heuristic:
            assert "Known false positives" in (PACK / "rule-tests" / f"{path.stem}-test.yml").read_text()


def test_ast_grep_test_passes() -> None:
    binary = shutil.which("ast-grep")
    if binary is None:
        pytest.skip("ast-grep is not on PATH (the `sg` command is often another program)")
    result = subprocess.run([binary, "test"], cwd=PACK, capture_output=True, text=True)
    assert result.returncode == 0, result.stdout + result.stderr
    assert f"{len(RULES)} passed; 0 failed" in result.stdout


# ---- linter configurations, read as files ----


def test_the_pmd_ruleset_leaves_out_what_the_findings_call_stale_or_noisy() -> None:
    ruleset = (CHECKS / "pmd" / "ruleset.xml").read_text()
    referenced = set(re.findall(r'<rule ref="category/java/\w+\.xml/(\w+)"', ruleset))
    left_out = {
        "AvoidSynchronizedAtMethodLevel",
        "AvoidSynchronizedStatement",
        "AvoidUsingVolatile",
        "DoNotUseThreads",
        "NoPackage",
    }
    assert referenced and not referenced & left_out
    assert {"OverrideBothEqualsAndHashcode", "ExhaustiveSwitchHasDefault", "CommentRequired"} <= referenced


def test_the_checkstyle_config_leaves_out_checks_that_misread_jdk_25_code() -> None:
    config = (CHECKS / "checkstyle" / "checkstyle.xml").read_text()
    modules = set(re.findall(r'<module name="(\w+)"', config))
    assert not modules & {"MissingJavadocMethod", "MissingJavadocType", "JavadocMethod", "MissingSwitchDefault"}
    assert {"EqualsHashCode", "IllegalType", "UnusedCatchParameterShouldBeUnnamed"} <= modules
    assert "ArrayList" in config


def test_error_prone_switches_on_the_checks_that_are_off_by_default() -> None:
    properties = (CHECKS / "errorprone" / "errorprone.properties").read_text()
    for check in ("UnnecessaryDefaultInEnumSwitch", "PrivateConstructorForUtilityClass"):
        assert re.search(rf"^\s+-Xep:{check}:WARN\b", properties, re.M), check


def test_the_linter_project_forks_javac_with_the_shipped_jvm_options() -> None:
    """The pom passes jvm.config as -J flags; the two lists must stay the same."""
    shipped = (CHECKS / "errorprone" / "jvm.config").read_text().split()
    pom = (LINTERS / "pom.xml").read_text()
    assert re.findall(r"<arg>-J(--add-(?:exports|opens)=[^<]+)</arg>", pom) == shipped


def test_the_linter_project_reads_every_shipped_file() -> None:
    pom = (LINTERS / "pom.xml").read_text()
    for shipped in (
        "javac/javac.properties",
        "errorprone/errorprone.properties",
        "pmd/ruleset.xml",
        "checkstyle/checkstyle.xml",
        "spotbugs/exclude.xml",
    ):
        assert (CHECKS / shipped).is_file(), shipped
        assert "${checks.dir}/" + shipped in pom, shipped
    assert "<targetJdk>25</targetJdk>" in pom


# ---- the linter project ----


def jdk_25() -> Path | None:
    home = os.environ.get("JAVA_HOME")
    release = Path(home, "release") if home else None
    if release and release.is_file() and re.search(r'^JAVA_VERSION="25[."]', release.read_text(), re.M):
        return Path(home)
    return None


def test_the_linter_project_passes(tmp_path: Path) -> None:
    if jdk_25() is None:
        pytest.skip("JAVA_HOME does not point at a JDK 25, which the linter project needs")
    maven = os.environ.get("MVN") or shutil.which("mvn")
    if maven is None:
        pytest.skip("Maven is not available: put mvn on PATH or set MVN")
    result = subprocess.run(
        [maven, "-B", "-q", "clean", "verify", f"-Dlinters.build.dir={tmp_path / 'build'}"],
        cwd=LINTERS,
        capture_output=True,
        text=True,
        timeout=1800,
    )
    report = "\n".join(line for line in result.stdout.splitlines() if not line.startswith("ok "))
    assert result.returncode == 0, report + result.stderr[-4000:]
    assert "LINTER TESTS OK" in result.stdout
