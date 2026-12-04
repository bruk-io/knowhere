"""The installer: where the rules go, and what happens to a copy that is already there."""

from __future__ import annotations

import importlib.machinery
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts" / "install"
NAME = json.loads((ROOT / ".claude-plugin" / "plugin.json").read_text())["name"]
RULES = sorted(path.name for path in (ROOT / "rules").glob("*.md"))

_loader = importlib.machinery.SourceFileLoader("install_script", str(SCRIPT))
_spec = importlib.util.spec_from_loader("install_script", _loader)
assert _spec is not None
install = importlib.util.module_from_spec(_spec)
sys.modules["install_script"] = install
_loader.exec_module(install)


def run(cwd: Path, *arguments: str, home: Path | None = None) -> subprocess.CompletedProcess[str]:
    env = {"PATH": "/usr/bin:/bin", "HOME": str(home or cwd)}
    return subprocess.run(
        [sys.executable, str(SCRIPT), *arguments],
        cwd=cwd,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )


# --- plan: pure ------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("there", "force", "remove", "expected"),
    [
        (None, False, False, "install"),
        (b"same", False, False, "unchanged"),
        (b"edited", False, False, "kept"),
        (b"edited", True, False, "replace"),
        (None, False, True, "absent"),
        (b"same", False, True, "remove"),
        (b"edited", False, True, "kept"),
        (b"edited", True, True, "remove"),
    ],
)
def test_plan_decides_one_file(there: bytes | None, force: bool, remove: bool, expected: str) -> None:
    existing = {} if there is None else {"domain.md": there}
    assert install.plan({"domain.md": b"same"}, existing, force, remove) == {"domain.md": expected}


def test_parse_picks_the_place(tmp_path: Path) -> None:
    (tmp_path / ".git").mkdir()
    inside = tmp_path / "src" / "domain"
    inside.mkdir(parents=True)
    assert install.parse([], inside, {}, "x").target == tmp_path / ".claude" / "rules" / "x"
    assert (
        install.parse(["--project", str(inside)], tmp_path, {}, "x").target
        == inside / ".claude" / "rules" / "x"
    )
    assert install.parse(["--user"], inside, {"CLAUDE_CONFIG_DIR": "/cfg"}, "x").target == Path(
        "/cfg/rules/x"
    )
    for bad in (["--project", "--user"], ["--nope"], ["somewhere"]):
        with pytest.raises(install.UsageError):
            install.parse(bad, inside, {}, "x")


# --- the script, run ---------------------------------------------------------------------------


def test_the_default_installs_into_the_checkout_that_holds_the_directory(tmp_path: Path) -> None:
    (tmp_path / ".git").mkdir()
    inside = tmp_path / "src"
    inside.mkdir()
    done = run(inside)
    target = tmp_path / ".claude" / "rules" / NAME
    assert done.returncode == 0, done.stderr
    assert sorted(path.name for path in target.iterdir()) == RULES
    for name in RULES:
        assert (target / name).read_bytes() == (ROOT / "rules" / name).read_bytes()
    again = run(inside)
    assert again.returncode == 0 and again.stdout.count("already there") == len(RULES)


def test_user_installs_under_the_home_configuration_and_touches_no_project(tmp_path: Path) -> None:
    project, home = tmp_path / "project", tmp_path / "home"
    project.mkdir()
    home.mkdir()
    assert run(project, "--user", home=home).returncode == 0
    assert sorted(path.name for path in (home / ".claude" / "rules" / NAME).iterdir()) == RULES
    assert not (project / ".claude").exists()


def test_an_edited_copy_is_kept_until_forced(tmp_path: Path) -> None:
    assert run(tmp_path).returncode == 0
    edited = tmp_path / ".claude" / "rules" / NAME / RULES[0]
    edited.write_text("mine\n")
    kept = run(tmp_path)
    assert kept.returncode == 1 and "was kept" in kept.stdout and edited.read_text() == "mine\n"
    assert run(tmp_path, "--force").returncode == 0
    assert edited.read_bytes() == (ROOT / "rules" / RULES[0]).read_bytes()


def test_dry_run_writes_nothing(tmp_path: Path) -> None:
    done = run(tmp_path, "--dry-run")
    assert (
        done.returncode == 0
        and "dry run" in done.stdout
        and done.stdout.count("would be installed") == len(RULES)
    )
    assert not (tmp_path / ".claude").exists()


def test_remove_takes_its_own_copies_and_leaves_an_edited_one(tmp_path: Path) -> None:
    assert run(tmp_path).returncode == 0
    target = tmp_path / ".claude" / "rules" / NAME
    (target / RULES[0]).write_text("mine\n")
    (target / "someone-elses.md").write_text("not ours\n")
    done = run(tmp_path, "--remove")
    assert done.returncode == 1
    assert sorted(path.name for path in target.iterdir()) == sorted([RULES[0], "someone-elses.md"])
    assert run(tmp_path, "--remove", "--force").returncode == 0
    assert [path.name for path in target.iterdir()] == ["someone-elses.md"]


def test_removing_everything_removes_the_folder(tmp_path: Path) -> None:
    assert run(tmp_path).returncode == 0
    assert run(tmp_path, "--remove").returncode == 0
    assert not (tmp_path / ".claude" / "rules" / NAME).exists()


def test_a_usage_error_exits_2_and_writes_nothing(tmp_path: Path) -> None:
    done = run(tmp_path, "--project", "--user")
    assert done.returncode == 2 and "pick one" in done.stderr
    assert not (tmp_path / ".claude").exists()


def test_what_is_installed_is_a_valid_rule_as_it_stands(tmp_path: Path) -> None:
    assert run(tmp_path).returncode == 0
    for name in RULES:
        text = (tmp_path / ".claude" / "rules" / NAME / name).read_text()
        assert text.startswith("---\npaths:\n") and "{" not in text
