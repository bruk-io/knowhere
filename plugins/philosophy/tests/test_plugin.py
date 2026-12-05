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


def test_names_no_other_plugin() -> None:
    """philosophy stands alone: nothing it loads names another plugin's skills or agents."""
    named = {
        (p.relative_to(ROOT).as_posix(), m)
        for p in TEXT
        if p.name != "CHANGELOG.md"
        for m in re.findall(r"\b[a-z][a-z-]+:[a-z][a-z-]+-[a-z-]+\b", p.read_text())
        if not m.startswith(("http", "https"))
    }
    assert named == set()


def test_no_em_or_en_dashes() -> None:
    offenders = [
        p.relative_to(ROOT).as_posix() for p in TEXT if re.search("[\\u2013\\u2014]", p.read_text())
    ]
    assert offenders == []
