"""The templates follow the conventions in references/shell.md that a program can see."""

from __future__ import annotations

import re
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL = ROOT / "skills" / "writing-bash-scripts"
TEMPLATES = SKILL / "templates"
LIBRARY = TEMPLATES / "scripts" / "lib.sh"
EXAMPLE = TEMPLATES / "scripts" / "example"

# Each entry says why.
SHELL_RULES = (
    (r"^#!/usr/bin/env bash\n", True, "starts with #!/usr/bin/env bash, so env finds bash wherever it is"),
    (r"^\s*set -E?euo pipefail$", True, "sets -euo pipefail, so a failure anywhere stops the script"),
    (r"(^|[;&|(]\s*)echo\b", False, "uses printf, because echo treats -n, -e and backslashes differently between shells"),
    (r"\bsed\s+(-[a-zA-Z]*\s+)*-i", False, "edits through a temporary file, because sed -i needs a backup suffix on macOS"),
    (r"(^|[;&|(]\s*)which\b", False, "finds programs with command -v, because which varies between systems"),
    (r"\bgetopt\b(?!s)", False, "parses flags with getopts or a while loop, because getopt differs on macOS and Linux"),
    (r"declare\s+-A|\bmapfile\b|\breadarray\b|\$\{[A-Za-z_][A-Za-z0-9_]*(,,?|\^\^?)\}|local\s+-n", False, "stays within bash 3.2, which a stock Mac has"),
)


def test_the_templates_follow_the_shell_reference() -> None:
    for path in (EXAMPLE, LIBRARY):
        text = path.read_text(encoding="utf-8")
        for pattern, required, why in SHELL_RULES:
            if required and path == LIBRARY:
                continue  # it is sourced, never run, so it has no shebang or options of its own
            found = re.search(pattern, text, re.MULTILINE) is not None
            assert found == required, "%s: a script %s" % (path, why)


def test_the_templates_pass_shellcheck_with_their_own_settings() -> None:
    """Runs ShellCheck through uvx, so nothing has to be installed beyond uv."""
    done = subprocess.run(
        ["uvx", "--quiet", "--from", "shellcheck-py", "shellcheck", "--rcfile", str(TEMPLATES / ".shellcheckrc")]
        + [str(EXAMPLE), str(LIBRARY)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert done.returncode == 0, done.stdout + done.stderr


def test_the_error_trap_says_which_command_failed(tmp_path: Path) -> None:
    shutil.copy2(LIBRARY, tmp_path / "lib.sh")
    example = EXAMPLE.read_text(encoding="utf-8")
    failing = example.replace("    printf 'hello, %s\\n' \"$name\"\n", "    false\n")
    assert failing != example
    script = tmp_path / "fails"
    script.write_text(failing, encoding="utf-8")
    script.chmod(0o755)
    done = subprocess.run([str(script), "--name", "x"], capture_output=True, text=True, check=False)
    assert done.returncode == 1, done
    assert "line" in done.stderr and "false exited with 1" in done.stderr, done.stderr


def test_help_goes_to_stdout_and_a_mistake_exits_64(tmp_path: Path) -> None:
    shutil.copy2(LIBRARY, tmp_path / "lib.sh")
    script = tmp_path / "example"
    shutil.copy2(EXAMPLE, script)
    helped = subprocess.run([str(script), "--help"], capture_output=True, text=True, check=False)
    assert helped.returncode == 0 and helped.stdout, helped
    wrong = subprocess.run([str(script), "--no-such-option"], capture_output=True, text=True, check=False)
    assert wrong.returncode == 64 and wrong.stdout == "", wrong


def test_the_library_keeps_the_original_licence() -> None:
    text = LIBRARY.read_text(encoding="utf-8")
    assert "Copyright (c) Samuel Leslie" in text
    assert "Permission is hereby granted, free of charge" in text


def test_every_skill_path_exists() -> None:
    text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
    for target in re.findall(r"\$\{CLAUDE_SKILL_DIR\}/([\w./-]+)", text):
        assert (SKILL / target).exists(), target


def test_no_em_or_en_dashes() -> None:
    for path in ROOT.rglob("*.md"):
        assert not re.search("[–—]", path.read_text(encoding="utf-8")), path
