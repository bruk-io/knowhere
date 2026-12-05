"""Cross-file checks: every name and path the plugin's text points at exists."""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEXT = sorted(
    p
    for p in ROOT.rglob("*")
    if p.suffix in (".md", ".json") and ".git" not in p.parts and "tests" not in p.parts
)
SKILLS = {p.parent.name for p in ROOT.glob("skills/*/SKILL.md")}


def test_every_python_idioms_name_resolves() -> None:
    named = {
        (path.relative_to(ROOT).as_posix(), name)
        for path in TEXT
        for name in re.findall(r"python-idioms:([a-z][a-z-]*)", path.read_text())
    }
    assert {(where, name) for where, name in named if name not in SKILLS} == set()


def test_every_plugin_path_exists() -> None:
    pattern = r"(?:\$\{CLAUDE_PLUGIN_ROOT\}|\{plugin_root\})/([\w./-]+)"
    pointed = {
        (path.relative_to(ROOT).as_posix(), target)
        for path in TEXT
        for target in re.findall(pattern, path.read_text())
    }
    assert pointed and {(w, t) for w, t in pointed if not (ROOT / t).exists()} == set()



def test_versions_agree() -> None:
    plugin = json.loads((ROOT / ".claude-plugin" / "plugin.json").read_text())
    changelog = (ROOT / "CHANGELOG.md").read_text()
    assert "## %s" % plugin["version"] in changelog


def test_no_em_or_en_dashes() -> None:
    offenders = [
        p.relative_to(ROOT).as_posix() for p in TEXT if re.search("[\\u2013\\u2014]", p.read_text())
    ]
    assert offenders == []
