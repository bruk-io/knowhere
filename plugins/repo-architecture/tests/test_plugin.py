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
        assert "COPY scripts/lib.sh ./scripts/" in lines, path
        assert ".env" not in text, path
        assert "Not built into an image yet" in text.splitlines()[0], path


SHELL_SKILL = ROOT / "skills" / "writing-the-entrypoint"
SHELL_TEMPLATES = SHELL_SKILL / "templates"
LIBRARY = SHELL_TEMPLATES / "scripts" / "lib.sh"
ENTRYPOINTS = [SHELL_TEMPLATES / "entrypoint"] + [path for path in TEMPLATES if path.name == "entrypoint"]
FIXTURE_ENTRYPOINTS = sorted((ROOT / "evals" / "_fixtures").glob("*/entrypoint"))
COMMANDS_START = "# ---- commands: the part each repository writes ----\n"
COMMANDS_END = "# ---- end of commands ----\n"


def _in_a_repository(entrypoint: Path, tmp_path: Path) -> Path:
    """An entrypoint sources scripts/lib.sh, so it runs from a folder that has both."""
    import shutil

    shutil.copy2(entrypoint, tmp_path / "entrypoint")
    (tmp_path / "scripts").mkdir(exist_ok=True)
    shutil.copy2(LIBRARY, tmp_path / "scripts" / "lib.sh")
    return tmp_path / "entrypoint"


def test_every_entrypoint_template_meets_the_contract_for_an_unknown_command(tmp_path: Path) -> None:
    import subprocess

    for index, path in enumerate(ENTRYPOINTS):
        text = path.read_text(encoding="utf-8")
        for command in ("setup", "run", "test", "check", "doctor"):
            assert "\n        %s) cmd_" % command in text, (path, command)
        folder = tmp_path / str(index)
        folder.mkdir()
        script = _in_a_repository(path, folder)
        done = subprocess.run([str(script), "no-such-command"], capture_output=True, text=True, check=False)
        assert done.returncode == 64 and done.stdout == "", path
        assert "setup | run | test [unit|integration|e2e] | check | doctor" in done.stderr, path
        helped = subprocess.run([str(script), "--help"], capture_output=True, text=True, check=False)
        assert helped.returncode == 0 and helped.stdout.startswith("usage: entrypoint"), path
        wrong = subprocess.run([str(script), "--no-such-option"], capture_output=True, text=True, check=False)
        assert wrong.returncode == 64 and wrong.stdout == "", path


def test_every_entrypoint_differs_from_the_template_only_in_its_commands() -> None:
    """Outside the commands block every repository's entrypoint is the same, so it behaves the same."""

    def frame(path: Path) -> str:
        text = path.read_text(encoding="utf-8")
        return text[: text.index(COMMANDS_START)] + text[text.index(COMMANDS_END) :]

    expected = frame(SHELL_TEMPLATES / "entrypoint")
    for path in ENTRYPOINTS[1:] + FIXTURE_ENTRYPOINTS:
        assert frame(path) == expected, "%s changes the template outside its commands" % path


def test_every_example_carries_the_current_library() -> None:
    library = LIBRARY.read_text(encoding="utf-8")
    for entrypoint in FIXTURE_ENTRYPOINTS:
        copy = entrypoint.parent / "scripts" / "lib.sh"
        assert copy.read_text(encoding="utf-8") == library, copy


def test_the_library_keeps_the_original_licence() -> None:
    text = LIBRARY.read_text(encoding="utf-8")
    assert "Copyright (c) Samuel Leslie" in text
    assert "Permission is hereby granted, free of charge" in text


def test_the_shell_templates_pass_shellcheck_with_their_own_settings() -> None:
    """Runs ShellCheck through uvx, so nothing has to be installed beyond uv."""
    import subprocess

    scripts = [SHELL_TEMPLATES / "entrypoint", LIBRARY, SHELL_TEMPLATES / "scripts" / "example"]
    done = subprocess.run(
        ["uvx", "--quiet", "--from", "shellcheck-py", "shellcheck", "--rcfile", str(SHELL_TEMPLATES / ".shellcheckrc")]
        + [str(path) for path in scripts],
        capture_output=True,
        text=True,
        check=False,
    )
    assert done.returncode == 0, done.stdout + done.stderr


def test_the_error_trap_says_which_command_failed(tmp_path: Path) -> None:
    import shutil
    import subprocess

    (tmp_path / "scripts").mkdir()
    shutil.copy2(LIBRARY, tmp_path / "scripts" / "lib.sh")
    example = (SHELL_TEMPLATES / "scripts" / "example").read_text(encoding="utf-8")
    failing = example.replace("    printf 'hello, %s\\n' \"$name\"\n", "    false\n")
    assert failing != example
    script = tmp_path / "scripts" / "fails"
    script.write_text(failing, encoding="utf-8")
    script.chmod(0o755)
    done = subprocess.run([str(script), "--name", "x"], capture_output=True, text=True, check=False)
    assert done.returncode == 1, done
    assert "line" in done.stderr and "false exited with 1" in done.stderr, done.stderr


# What the writing-the-entrypoint skill's references/shell.md rules out that a program can see. Each entry says why.
SHELL_RULES = (
    (r"^#!/usr/bin/env bash\n", True, "starts with #!/usr/bin/env bash, so env finds bash wherever it is"),
    (r"^\s*set -E?euo pipefail$", True, "sets -euo pipefail, so a failure anywhere stops the script"),
    (r"(^|[;&|(]\s*)echo\b", False, "uses printf, because echo treats -n, -e and backslashes differently between shells"),
    (r"\bsed\s+(-[a-zA-Z]*\s+)*-i", False, "edits through a temporary file, because sed -i needs a backup suffix on macOS"),
    (r"(^|[;&|(]\s*)which\b", False, "finds programs with command -v, because which varies between systems"),
    (r"\bgetopt\b(?!s)", False, "parses flags with getopts or a while loop, because getopt differs on macOS and Linux"),
    (r"declare\s+-A|\bmapfile\b|\breadarray\b|\$\{[A-Za-z_][A-Za-z0-9_]*(,,?|\^\^?)\}|local\s+-n", False, "stays within bash 3.2, which a stock Mac has"),
)


def test_every_shell_template_follows_the_shell_reference() -> None:
    import re

    executables = [path for path in SCRIPTS if path.read_text(encoding="utf-8").startswith("#!")]
    executables += [SHELL_TEMPLATES / "entrypoint", SHELL_TEMPLATES / "scripts" / "example"]
    executables += FIXTURE_ENTRYPOINTS
    for path in executables + [LIBRARY]:
        text = path.read_text(encoding="utf-8")
        for pattern, required, why in SHELL_RULES:
            if required and path == LIBRARY:
                continue  # it is sourced, never run, so it has no shebang or options of its own
            found = re.search(pattern, text, re.MULTILINE) is not None
            assert found == required, "%s: a script %s" % (path, why)


def test_a_step_reports_in_doctor_fixes_in_setup_and_skips_without_its_prerequisite(tmp_path: Path) -> None:
    import subprocess

    script = tmp_path / "steps"
    script.write_text(
        """#!/usr/bin/env bash
set -Eeuo pipefail
source %s
script_init
colour_init
marker=%s
fixable() { [[ -f $marker ]]; }
fix() { : > "$marker"; }
never() { return 1; }
step_mode="$1" step_problems=0
step 'fixable thing' fixable fix 'do it by hand'
step 'manual thing' never '' 'Connect to the VPN.'
step 'dependent thing' fixable '' '' never
recommend 'nice thing' never 'Install it from the website.'
printf 'problems=%%s\\n' "$step_problems"
""" % (LIBRARY, tmp_path / "fixed"),
        encoding="utf-8",
    )
    script.chmod(0o755)
    doctor = subprocess.run([str(script), "check"], capture_output=True, text=True, check=False).stderr
    assert "FAIL  fixable thing\n      Run: ./entrypoint setup" in doctor
    assert "FAIL  manual thing\n      Connect to the VPN." in doctor
    assert "skip  dependent thing" in doctor
    assert "warn  nice thing\n      Install it from the website." in doctor
    assert not (tmp_path / "fixed").exists()
    setup = subprocess.run([str(script), "fix"], capture_output=True, text=True, check=False)
    assert "fix   fixable thing\nok    fixable thing" in setup.stderr
    assert "FAIL  manual thing\n      Connect to the VPN." in setup.stderr
    assert (tmp_path / "fixed").exists() and "problems=1" in setup.stdout


# The plugin is for any organisation, so nothing in it names the one its examples came
# from. Each term is a name or a tool specific to that organisation.
EMPLOYER_TERMS = ("ebay", "raptor", "artifactory", "jfrog", "zeus-extension", "hub.tess", "tess.io", "lcinstream", "live-ecd")


def test_nothing_in_the_plugin_names_the_organisation_it_came_from() -> None:
    import re

    pattern = re.compile("|".join(re.escape(term) for term in EMPLOYER_TERMS), re.IGNORECASE)
    this_file = Path(__file__).resolve()
    offenders = []
    for path in sorted(ROOT.rglob("*")):
        if not path.is_file() or path.resolve() == this_file or "__pycache__" in path.parts:
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        offenders += ["%s: %s" % (path.relative_to(ROOT), m.group(0)) for m in pattern.finditer(text)]
    assert offenders == [], offenders
