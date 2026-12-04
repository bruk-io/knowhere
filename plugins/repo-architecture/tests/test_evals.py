"""Structural checks on the eval cases: each one loads, points at a real skill and can be set up.

What a case asks and how it is graded is the case's to change. Nothing here pins it.
"""

from __future__ import annotations

import os
import re
import subprocess
from pathlib import Path

import pytest

from conftest import JAVA, ROOT

EVALS = ROOT / "evals"
SKILLS = {path.parent.name for path in ROOT.glob("skills/*/SKILL.md")}
CASES = sorted(path.parent for path in EVALS.glob("*/*/prompt.md"))
KINDS = {"regex", "file_exists", "tool_used", "llm"}


def front(path: Path) -> str:
    text = path.read_text()
    assert text.startswith("---\n"), path
    return text.split("---\n")[1]


def test_there_are_cases_for_every_skill_claude_loads_on_its_own() -> None:
    manual = {
        path.parent.name
        for path in ROOT.glob("skills/*/SKILL.md")
        if "disable-model-invocation: true" in front(path)
    }
    assert {case.parent.name for case in CASES} == SKILLS - manual


@pytest.mark.parametrize("case", CASES, ids=lambda case: case.name)
def test_a_case_names_its_skill_and_says_what_good_looks_like(case: Path) -> None:
    skill = case.parent.name
    tags = re.search(r"^tags: \[(.+)\]$", front(case / "prompt.md"), re.M)
    assert tags and tags.group(1).split(", ")[0] == skill
    assert tags.group(1).split(", ")[1] in ("capability", "regression")
    described = (case / "case.yaml").read_text()
    assert "name: %s\n" % case.name in described and "expected_outcome: |\n" in described
    fired = (case / "graders" / "skill-fired.md").read_text()
    assert ':%s"' % skill in fired


@pytest.mark.parametrize("case", CASES, ids=lambda case: case.name)
def test_every_grader_has_a_kind_and_every_judge_has_both_verdicts(case: Path) -> None:
    graders = sorted((case / "graders").glob("*.md"))
    assert len(graders) >= 3
    for grader in graders:
        kind = re.search(r"^type: (\w+)$", front(grader), re.M)
        assert kind and kind.group(1) in KINDS, grader
        if kind.group(1) == "llm":
            body = grader.read_text().split("---\n", 2)[2]
            assert "PASS if" in body and "FAIL if" in body, grader


@pytest.mark.parametrize("case", CASES, ids=lambda case: case.name)
def test_a_case_that_names_a_setup_script_can_run_it(case: Path, tmp_path: Path) -> None:
    named = re.search(r"scaffold_script: (\S+)", (case / "case.yaml").read_text())
    if not named:
        assert not (case / "scaffold.sh").exists()
        return
    script = case / named.group(1)
    assert os.access(script, os.X_OK), script
    subprocess.run(["bash", str(script)], cwd=tmp_path, check=True)
    assert os.access(tmp_path / "entrypoint", os.X_OK)
    examples = (tmp_path / "src" / "domain" / "course.py", tmp_path / JAVA / "domain" / "course" / "Course.java")
    assert any(example.is_file() for example in examples)
