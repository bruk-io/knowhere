"""Structural checks: what the plugin's files point at exists, and its text keeps its form.

The wording of the rules and the skills is theirs to change. Nothing here pins it.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import globs

ROOT = Path(__file__).resolve().parent.parent
MANIFEST = json.loads((ROOT / ".claude-plugin" / "plugin.json").read_text())
NAME = MANIFEST["name"]
SKILLS = {path.parent.name for path in ROOT.glob("skills/*/SKILL.md")}
RULE_FILES = sorted(ROOT.glob("rules/*.md"))
RULES = {path.stem: path.read_text() for path in RULE_FILES}
CACHES = {"__pycache__", ".pytest_cache", ".ruff_cache", ".mypy_cache", ".git"}
TEXT = sorted(
    path
    for path in ROOT.rglob("*")
    if path.is_file()
    and not CACHES & set(path.parts)
    and path.suffix in (".md", ".json", ".py", ".sh", ".toml")
)
PROSE = [path for path in TEXT if path.suffix == ".md"]
# The only places the plugin's name may be spelled out. A rule names its skill literally,
# as a rule in `.claude/rules/` has to. The installer and the tests read plugin.json.
NAMED_IN = {
    ".claude-plugin/plugin.json",
    "README.md",
    "CHANGELOG.md",
    *("rules/" + path.name for path in RULE_FILES),
    # A grader that checks whether a skill loaded has to match the name Claude Code gives it.
    *(path.relative_to(ROOT).as_posix() for path in ROOT.glob("evals/*/*/graders/skill-fired.md")),
}


def test_the_text_files_were_found() -> None:
    assert len(TEXT) >= 15 and len(PROSE) >= 8


def test_the_plugin_ships_no_hooks() -> None:
    """Enforcement belongs to the repository's own check. The plugin only guides."""
    assert not (ROOT / "hooks").exists()
    assert "hooks" not in MANIFEST


def test_every_rule_file_is_a_valid_rule_as_it_stands() -> None:
    """`paths` with quoted globs, and nothing that switches a lint rule off."""
    assert len(RULES) >= 4
    for name, text in RULES.items():
        front = text.split("---\n")[1] if text.startswith("---\n") else ""
        quoted = [line.strip()[2:] for line in front.splitlines() if line.strip().startswith("- ")]
        assert front.startswith("paths:\n") and quoted, name
        assert all(re.fullmatch(r'"[^"]+"', glob) for glob in quoted), name
        assert globs.paths(text) == tuple(glob.strip('"') for glob in quoted), name
        assert "claude-lint-disable" not in text and "<!--" not in text and "{" not in text, name


def test_every_skill_a_rule_names_exists() -> None:
    named = set()
    for name, text in RULES.items():
        in_rule = set(re.findall(r"Skill\(%s:([a-z-]+)\)" % re.escape(NAME), text))
        assert in_rule, "%s names no skill" % name
        assert len(re.findall(r"Skill\(", text)) == len(re.findall(r"Skill\(%s:" % re.escape(NAME), text)), (
            name
        )
        named |= in_rule
    assert named and named <= SKILLS, named - SKILLS


def test_skill_names_start_with_a_gerund() -> None:
    assert SKILLS and all(name.split("-")[0].endswith("ing") for name in SKILLS)


def test_the_plugin_name_is_spelled_out_in_as_few_places_as_possible() -> None:
    spelled = {path.relative_to(ROOT).as_posix() for path in TEXT if NAME in path.read_text()}
    assert spelled <= NAMED_IN, spelled - NAMED_IN


def test_the_version_is_in_the_changelog() -> None:
    assert "## %s" % MANIFEST["version"] in (ROOT / "CHANGELOG.md").read_text()


def test_no_em_or_en_dashes() -> None:
    offenders = [p.relative_to(ROOT).as_posix() for p in TEXT if re.search("[\\u2013\\u2014]", p.read_text())]
    assert offenders == []


def test_prose_uses_canadian_spelling() -> None:
    american = re.compile(
        r"\b(behavior|color|center|favor|organiz\w+|analyz\w+|recogniz\w+|summariz\w+)\b", re.I
    )
    offenders = [
        (p.relative_to(ROOT).as_posix(), m.group(0)) for p in PROSE for m in american.finditer(p.read_text())
    ]
    assert offenders == []


TEMPLATES = sorted(
    p for p in (ROOT / "skills" / "starting-a-repository" / "references").glob("*/*") if p.is_file()
)
DOCKERFILES = [path for path in TEMPLATES if path.name == "Dockerfile"]
SCRIPTS = [path for path in TEMPLATES if path.name != "Dockerfile"]
LANGUAGES = ("python", "go", "java")


def test_there_is_an_entrypoint_and_a_dockerfile_for_each_language() -> None:
    names = {path.relative_to(path.parent.parent).as_posix() for path in TEMPLATES}
    assert {language + "/entrypoint" for language in LANGUAGES} <= names
    assert {language + "/Dockerfile" for language in LANGUAGES} <= names


def test_every_script_template_is_an_executable_bash_script_that_parses() -> None:
    import os
    import subprocess

    assert SCRIPTS
    for path in SCRIPTS:
        assert path.read_text(encoding="utf-8").startswith("#!/usr/bin/env bash\n"), path
        assert os.access(path, os.X_OK), path
        assert subprocess.run(["bash", "-n", str(path)], check=False).returncode == 0, path


def test_every_dockerfile_starts_the_app_through_the_entrypoint() -> None:
    """The image is one more caller of the contract, so it must not start the app another way."""
    assert len(DOCKERFILES) == len(LANGUAGES)
    for path in DOCKERFILES:
        text = path.read_text(encoding="utf-8")
        lines = [line for line in text.splitlines() if line and not line.startswith("#")]
        assert lines[-2:] == ['ENTRYPOINT ["./entrypoint"]', 'CMD ["run"]'], path
        assert "COPY entrypoint ./" in lines, path
        assert ".env" not in text, path
        assert "Not built into an image yet" in text.splitlines()[0], path


def test_every_entrypoint_template_meets_the_contract_for_an_unknown_command() -> None:
    import subprocess

    for path in TEMPLATES:
        if path.name != "entrypoint":
            continue
        text = path.read_text(encoding="utf-8")
        for command in ("run", "test", "check", "check-config", "doctor"):
            assert "  %s)" % command in text, (path, command)
        done = subprocess.run([str(path), "no-such-command"], capture_output=True, text=True, check=False)
        assert done.returncode != 0 and done.stdout == "", path
        assert "run | test [unit|integration|e2e] | check | check-config | doctor" in done.stderr, path


# What references/shell.md rules out that a program can see. Each entry says why.
SHELL_RULES = (
    (r"^#!/usr/bin/env bash\n", True, "starts with #!/usr/bin/env bash, so env finds bash wherever it is"),
    (r"^set -E?euo pipefail$", True, "sets -euo pipefail, so a failure anywhere stops the script"),
    (r"(^|[;&|(]\s*)echo\b", False, "uses printf, because echo treats -n, -e and backslashes differently between shells"),
    (r"\bsed\s+(-[a-zA-Z]*\s+)*-i", False, "edits through a temporary file, because sed -i needs a backup suffix on macOS"),
    (r"(^|[;&|(]\s*)which\b", False, "finds programs with command -v, because which varies between systems"),
    (r"\bgetopt\b(?!s)", False, "parses flags with getopts or a while loop, because getopt differs on macOS and Linux"),
    (r"declare\s+-A|\bmapfile\b|\breadarray\b|\$\{[A-Za-z_][A-Za-z0-9_]*(,,?|\^\^?)\}|local\s+-n", False, "stays within bash 3.2, which a stock Mac has"),
)


def test_every_shell_template_follows_the_shell_reference() -> None:
    import re

    shell_files = [path for path in SCRIPTS if path.read_text(encoding="utf-8").startswith("#!")]
    shell_files += sorted((ROOT / "evals" / "_fixtures").glob("*/entrypoint"))
    assert shell_files
    for path in shell_files:
        text = path.read_text(encoding="utf-8")
        for pattern, required, why in SHELL_RULES:
            found = re.search(pattern, text, re.MULTILINE) is not None
            assert found == required, "%s: a script %s" % (path, why)
