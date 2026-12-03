"""scripts/verify-adoption against the setups the skill documents, and broken copies of them.

The Maven project is assembled from the XML blocks in the skill's references/maven.md and
the Gradle build from the Kotlin block in references/gradle.md, each with the plugin's
checks/ copied to config/checks/, so a change to either reference is checked here too.
"""

from __future__ import annotations

import importlib.machinery
import importlib.util
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts" / "verify-adoption"
REFERENCES = ROOT / "skills" / "setting-up-java-checks" / "references"
MAVEN_MD = (REFERENCES / "maven.md").read_text()
GRADLE_MD = (REFERENCES / "gradle.md").read_text()


def load_script():
    loader = importlib.machinery.SourceFileLoader("verify_adoption", str(SCRIPT))
    spec = importlib.util.spec_from_loader("verify_adoption", loader)
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


VERIFY = load_script()


def fences(text: str, language: str) -> list[str]:
    return re.findall(r"```%s\n(.*?)```" % language, text, re.S)


def run(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run([sys.executable, str(SCRIPT), *args], capture_output=True, text=True)


def maven_project(directory: Path) -> Path:
    xml = fences(MAVEN_MD, "xml")
    properties = next(block for block in xml if block.lstrip().startswith("<properties>"))
    plugins = "".join(block for block in xml if "<plugin>" in block)
    (directory / "pom.xml").write_text(
        '<project xmlns="http://maven.apache.org/POM/4.0.0">\n'
        "  <modelVersion>4.0.0</modelVersion>\n"
        "  <groupId>example</groupId><artifactId>adopter</artifactId><version>1</version>\n"
        f"{properties}\n  <build><plugins>\n{plugins}  </plugins></build>\n</project>\n"
    )
    shutil.copytree(ROOT / "checks", directory / "config" / "checks")
    (directory / ".mvn").mkdir()
    shutil.copy(ROOT / "checks" / "errorprone" / "jvm.config", directory / ".mvn" / "jvm.config")
    return directory / "pom.xml"


def gradle_project(directory: Path) -> Path:
    (directory / "build.gradle.kts").write_text(fences(GRADLE_MD, "kotlin")[0])
    shutil.copytree(ROOT / "checks", directory / "config" / "checks")
    return directory / "build.gradle.kts"


def edit(path: Path, old: str | re.Pattern[str], new: str) -> None:
    text = path.read_text()
    changed = old.sub(new, text, count=1) if isinstance(old, re.Pattern) else text.replace(old, new, 1)
    assert changed != text, old
    path.write_text(changed)


# ---- the documented setups pass ----


def test_the_maven_setup_in_the_skill_passes(tmp_path: Path) -> None:
    maven_project(tmp_path)
    result = run(str(tmp_path))
    assert result.returncode == 0, result.stdout + result.stderr


def test_the_gradle_setup_in_the_skill_passes(tmp_path: Path) -> None:
    gradle_project(tmp_path)
    result = run(str(tmp_path))
    assert result.returncode == 0, result.stdout + result.stderr


# ---- broken copies fail, each with its own line ----

MAVEN_BREAKS = {
    "pmd level": (["<targetJdk>25</targetJdk>", "<targetJdk>21</targetJdk>"], "PMD targetJdk is 21, not 25"),
    "pmd bundled": ([re.compile(r"\s*<dependencies>\s*<!-- The plugin bundles PMD.*?</dependencies>", re.S), ""],
                    "PMD is not pinned"),
    "pmd old": (["<version>7.30.0</version>", "<version>7.17.0</version>"], "is 7.17.0, older than the tested 7.30.0"),
    "checkstyle old": (["<version>14.5.0</version>", "<version>10.12.0</version>"], "older than the tested 14.5.0"),
    "checkstyle bundled": ([re.compile(r"\s*<dependencies>\s*<!-- The plugin bundles Checkstyle.*?</dependencies>", re.S), ""],
                           "Checkstyle is not pinned"),
    "flag split out": (["<arg>-Xplugin:ErrorProne ${errorprone.flags}</arg>",
                        "<arg>-Xplugin:ErrorProne</arg><arg>-XepAllErrorsAsWarnings</arg>"], "is a separate argument"),
    "two plugin args": (["<arg>-Xplugin:ErrorProne ${errorprone.flags}</arg>",
                         "<arg>-Xplugin:ErrorProne</arg><arg>-Xplugin:ErrorProne ${errorprone.flags}</arg>"],
                        "2 -Xplugin:ErrorProne arguments"),
    "no compile policy": (["<arg>-XDcompilePolicy=simple</arg>", ""], "-XDcompilePolicy=simple is missing"),
    "no should-stop": (["<arg>--should-stop=ifError=FLOW</arg>", ""], "--should-stop=ifError=FLOW is missing"),
    "fork without -J": (["<compilerArgs>", "<fork>true</fork><compilerArgs>"], "10 of the 10 --add-exports"),
    "no lint": (["<arg>${javac.lint}</arg>", ""], "no javac -Xlint option"),
    "property in pom": (["<checks.dir>", "<errorprone.flags>-XepAllErrorsAsWarnings</errorprone.flags><checks.dir>"],
                        "defines the property errorprone.flags"),
    "no spotbugs filter": (["<excludeFilterFile>${checks.dir}/spotbugs/exclude.xml</excludeFilterFile>", ""],
                           "SpotBugs has no excludeFilterFile"),
}


@pytest.mark.parametrize("name", sorted(MAVEN_BREAKS))
def test_a_broken_maven_setup_is_reported(tmp_path: Path, name: str) -> None:
    pom = maven_project(tmp_path)
    (old, new), expected = MAVEN_BREAKS[name]
    edit(pom, old, new)
    result = run(str(tmp_path))
    assert result.returncode == 1, result.stdout
    assert expected in result.stdout, result.stdout


def test_missing_jvm_config_is_reported(tmp_path: Path) -> None:
    maven_project(tmp_path)
    (tmp_path / ".mvn" / "jvm.config").write_text("-Xmx1g\n")
    result = run(str(tmp_path))
    assert result.returncode == 1
    assert ".mvn/jvm.config: 10 of the 10 --add-exports/--add-opens options" in result.stdout


@pytest.mark.parametrize(
    ("config", "old", "new", "expected"),
    [
        ("checkstyle/checkstyle.xml", '<module name="EmptyCatchBlock"/>',
         '<module name="EmptyCatchBlock"/><module name="MissingSwitchDefault"/>', "MissingSwitchDefault is added back"),
        ("checkstyle/checkstyle.xml", '<module name="EmptyCatchBlock"/>',
         '<module name="EmptyCatchBlock"/><module name="MissingJavadocMethod"/>', "MissingJavadocMethod is added back"),
        ("pmd/ruleset.xml", '<rule ref="category/java/multithreading.xml/DoubleCheckedLocking"/>',
         '<rule ref="category/java/multithreading.xml/AvoidSynchronizedStatement"/>',
         "AvoidSynchronizedStatement is added back"),
        ("pmd/ruleset.xml", '<rule ref="category/java/multithreading.xml/DoubleCheckedLocking"/>',
         '<rule ref="category/java/multithreading.xml"/>', "brings in AvoidSynchronizedAtMethodLevel"),
    ],
)
def test_a_left_out_rule_added_back_is_reported(tmp_path: Path, config: str, old: str, new: str, expected: str) -> None:
    for make in (maven_project, gradle_project):
        project = tmp_path / make.__name__
        project.mkdir()
        make(project)
        edit(project / "config" / "checks" / config, old, new)
        result = run(str(project))
        assert result.returncode == 1, (make.__name__, result.stdout)
        assert expected in result.stdout, (make.__name__, result.stdout)


def test_a_whole_category_with_excludes_passes(tmp_path: Path) -> None:
    maven_project(tmp_path)
    excludes = "".join(f'<exclude name="{rule}"/>' for rule in VERIFY.LEFT_OUT_PMD)
    edit(tmp_path / "config" / "checks" / "pmd" / "ruleset.xml",
         '<rule ref="category/java/multithreading.xml/DoubleCheckedLocking"/>',
         f'<rule ref="category/java/multithreading.xml">{excludes}</rule>')
    assert run(str(tmp_path)).returncode == 0


GRADLE_BREAKS = {
    "pmd bundled": (['    toolVersion = "7.30.0"                 // Gradle 8.14 defaults to PMD 6.55.0\n', ""],
                    "PMD toolVersion is not set, so Gradle runs PMD 6.55.0"),
    "pmd old": (['toolVersion = "7.30.0"', 'toolVersion = "7.10.0"'], "PMD toolVersion is 7.10.0"),
    "checkstyle bundled": (['    toolVersion = "14.5.0"                 // Gradle 8.14 defaults to Checkstyle 9.3\n', ""],
                           "Checkstyle toolVersion is not set"),
    "checkstyle old": (['toolVersion = "14.5.0"', 'toolVersion = "10.20.0"'], "Checkstyle toolVersion is 10.20.0"),
    "plugin by hand": (["tasks.withType<JavaCompile>().configureEach {",
                        'tasks.withType<JavaCompile>().configureEach {\n    options.compilerArgs.add("-Xplugin:ErrorProne")'],
                       "added by hand"),
    "no flags": ([re.compile(r"\s*options\.errorprone\.errorproneArgs\.addAll\(.*?\n    \)", re.S), ""],
                 "errorprone.flags) are not passed"),
    "multithreading category": (["ruleSets = listOf()", 'ruleSets = listOf("category/java/multithreading.xml")'],
                                "whole multithreading category"),
    "no spotbugs filter": (['    excludeFilter = checks.resolve("spotbugs/exclude.xml")\n', ""], "SpotBugs has no excludeFilter"),
    "no lint": (['    options.compilerArgs.add(checkProperty("javac/javac.properties", "javac.lint"))\n', ""],
                "no javac -Xlint option"),
}


@pytest.mark.parametrize("name", sorted(GRADLE_BREAKS))
def test_a_broken_gradle_setup_is_reported(tmp_path: Path, name: str) -> None:
    build = gradle_project(tmp_path)
    (old, new), expected = GRADLE_BREAKS[name]
    edit(build, old, new)
    result = run(str(tmp_path))
    assert result.returncode == 1, result.stdout
    assert expected in result.stdout, result.stdout


def test_usage_errors_exit_2(tmp_path: Path) -> None:
    assert run(str(tmp_path)).returncode == 2
    assert run("a", "b").returncode == 2
    (tmp_path / "pom.xml").write_text("<project>")
    assert run(str(tmp_path)).returncode == 2


# ---- one set of version numbers ----


def maven_md_versions() -> dict[str, set[str]]:
    found: dict[str, set[str]] = {}
    names = {
        "pmd-core": "pmd", "pmd-java": "pmd", "pmd-javascript": "pmd", "pmd-jsp": "pmd",
        "checkstyle": "checkstyle", "error_prone_core": "errorprone", "spotbugs": "spotbugs",
    }
    for block in fences(MAVEN_MD, "xml"):
        for artifact, version in re.findall(r"<artifactId>([\w.-]+)</artifactId>\s*<version>([^<]+)</version>", block):
            found.setdefault(names.get(artifact, artifact), set()).add(version)
    return found


def test_maven_md_pins_the_versions_the_script_holds() -> None:
    found = maven_md_versions()
    assert found and all(VERIFY.VERSIONS.get(key) == only for key, (only,) in found.items()), found
    assert set(found) == {key for key in VERIFY.VERSIONS if not key.startswith("gradle-")}


def test_gradle_md_pins_the_versions_the_script_holds() -> None:
    build = fences(GRADLE_MD, "kotlin")[0]
    tool_versions = dict(re.findall(r"^(\w+) \{\n\s*toolVersion = \"([^\"]+)\"", build, re.M))
    assert tool_versions == {key: VERIFY.VERSIONS[key] for key in ("pmd", "checkstyle", "spotbugs")}
    assert f'id("com.github.spotbugs") version "{VERIFY.VERSIONS["gradle-spotbugs-plugin"]}"' in build
    assert f'id("net.ltgt.errorprone") version "{VERIFY.VERSIONS["gradle-errorprone-plugin"]}"' in build
    assert f'error_prone_core:{VERIFY.VERSIONS["errorprone"]}"' in build


def test_the_linter_project_tests_the_same_versions() -> None:
    pom = (ROOT / "tests" / "linters" / "pom.xml").read_text()
    properties = dict(re.findall(r"<([\w.-]+)\.version>([^<]+)</", pom))
    names = {
        "errorprone": "errorprone",
        "pmd": "pmd",
        "checkstyle": "checkstyle",
        "spotbugs": "spotbugs",
        "compiler-plugin": "maven-compiler-plugin",
        "pmd-plugin": "maven-pmd-plugin",
        "checkstyle-plugin": "maven-checkstyle-plugin",
        "spotbugs-plugin": "spotbugs-maven-plugin",
        "properties-plugin": "properties-maven-plugin",
    }
    assert {name: properties[name] for name in names} == {name: VERIFY.VERSIONS[key] for name, key in names.items()}


def test_every_version_named_in_prose_is_tested_or_bundled() -> None:
    """A tool version written anywhere in the skill or the shipped files is one the script knows."""
    known = {
        "PMD": {VERIFY.VERSIONS["pmd"], *VERIFY.BUNDLED.values()},
        "Checkstyle": {VERIFY.VERSIONS["checkstyle"], *VERIFY.BUNDLED.values()},
        "Error Prone": {VERIFY.VERSIONS["errorprone"]},
        "SpotBugs": {VERIFY.VERSIONS["spotbugs"]},
    }
    texts = [*REFERENCES.parent.rglob("*.md"), *(p for p in (ROOT / "checks").rglob("*") if p.suffix in (".xml", ".properties"))]
    for path in texts:
        for tool, version in re.findall(r"\b(PMD|Checkstyle|Error Prone|SpotBugs) (\d+\.\d+(?:\.\d+)?)\b", path.read_text()):
            assert version in known[tool], (path.name, tool, version)
