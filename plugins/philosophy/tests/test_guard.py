"""Tests for hooks/guard.py and the guard.sh shell in front of it."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "hooks"))

import guard  # noqa: E402


@pytest.mark.parametrize(
    ("command", "default_branch", "denied"),
    [
        ("git init", "", True),
        ("git init -q new-repo", "master", True),
        ("cd x && git -C new init", "", True),
        ("git init -b main", "", False),
        ("git -C new init --initial-branch=main", "", False),
        ("git init", "main", False),
        ("git status", "", False),
    ],
)
def test_git_init_starts_on_main(command: str, default_branch: str, denied: bool) -> None:
    decision = guard.decide("Bash", {"command": command}, default_branch)
    assert (decision is not None and decision.verdict == "deny") is denied


def test_other_tools_are_left_alone() -> None:
    assert guard.decide("Write", {"file_path": "/repo/git init.txt"}) is None


def payload(command: str) -> dict:
    return {"hook_event_name": "PreToolUse", "tool_name": "Bash", "tool_input": {"command": command}}


def run(environment: dict[str, str], payload_text: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["sh", str(ROOT / "hooks" / "guard.sh")],
        input=payload_text,
        capture_output=True,
        text=True,
        env=environment,
        timeout=20,
    )


def test_hook_skips_python_for_unrelated_calls(tmp_path: Path) -> None:
    broken = tmp_path / "bin"
    broken.mkdir()
    (broken / "python3").write_text("#!/bin/sh\necho python started >&2\nexit 3\n")
    (broken / "python3").chmod(0o755)
    path = "%s:%s" % (broken, os.environ["PATH"])
    env = dict(os.environ, CLAUDE_PLUGIN_ROOT=str(ROOT), PATH=path)
    result = run(env, json.dumps(payload("uv run pytest")))
    assert (result.returncode, result.stdout, result.stderr) == (0, "", "")


def test_hook_reaches_python_for_git_init(tmp_path: Path) -> None:
    env = dict(os.environ, CLAUDE_PLUGIN_ROOT=str(ROOT))
    result = run(env, json.dumps(payload("git init -q --template= x")))
    assert result.returncode == 0, result.stderr
    decision = json.loads(result.stdout)["hookSpecificOutput"] if result.stdout else {}
    default = subprocess.run(
        ["git", "config", "--get", "init.defaultBranch"], capture_output=True, text=True
    ).stdout.strip()
    assert decision.get("permissionDecision") == (None if default == "main" else "deny")


def test_hook_fails_open_on_bad_input() -> None:
    env = dict(os.environ, CLAUDE_PLUGIN_ROOT=str(ROOT))
    result = run(env, "git init but not json")
    assert result.returncode == 0 and result.stdout == ""
    assert "guard skipped" in result.stderr
