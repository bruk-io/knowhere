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
CACHES = {"__pycache__", ".pytest_cache", ".ruff_cache", ".mypy_cache", ".git", "target"}
TEXT = sorted(
    path
    for path in ROOT.rglob("*")
    if path.is_file()
    and not CACHES & set(path.parts)
    and path.suffix in (".md", ".json", ".py", ".sh", ".toml", ".yml", ".xml", ".java")
)
PROSE = [path for path in TEXT if path.suffix == ".md"]
# The only places the plugin's name may be spelled out. A rule names its skill literally,
# as a rule in `.claude/rules/` has to. The installer and the tests read plugin.json.
NAMED_IN = {
    ".claude-plugin/plugin.json",
    "README.md",
    "CHANGELOG.md",
    *("rules/" + path.name for path in RULE_FILES),
}
NAMED_UNDER = ("checks/", "tests/linters/", "skills/setting-up-java-checks/")


def test_the_plugin_ships_no_hooks() -> None:
    """Enforcement belongs to the repository's own build. The plugin only guides."""
    assert not (ROOT / "hooks").exists()
    assert "hooks" not in MANIFEST


def test_every_rule_file_is_a_valid_rule_as_it_stands() -> None:
    """`paths` with quoted globs, and nothing that switches a lint rule off."""
    assert RULES
    for name, text in RULES.items():
        front = text.split("---\n")[1] if text.startswith("---\n") else ""
        quoted = [line.strip()[2:] for line in front.splitlines() if line.strip().startswith("- ")]
        assert front.startswith("paths:\n") and quoted, name
        assert all(re.fullmatch(r'"[^"]+"', glob) for glob in quoted), name
        assert globs.paths(text) == tuple(glob.strip('"') for glob in quoted), name
        assert "claude-lint-disable" not in text and "<!--" not in text and "{" not in text, name


def test_every_rule_applies_to_java_sources() -> None:
    for name, text in RULES.items():
        assert globs.matches("src/main/java/com/acme/Order.java", globs.paths(text)), name
        assert not globs.matches("README.md", globs.paths(text)), name


def test_every_skill_a_rule_names_exists() -> None:
    named = set()
    for name, text in RULES.items():
        in_rule = set(re.findall(r"Skill\(%s:([a-z-]+)\)" % re.escape(NAME), text))
        assert in_rule, "%s names no skill" % name
        assert len(re.findall(r"Skill\(", text)) == len(re.findall(r"Skill\(%s:" % re.escape(NAME), text)), name
        named |= in_rule
    assert named and named <= SKILLS, named - SKILLS


def test_every_reference_a_skill_links_exists() -> None:
    for skill in ROOT.glob("skills/*/SKILL.md"):
        for target in re.findall(r"\]\((references/[^)#]+)", skill.read_text()):
            assert (skill.parent / target).is_file(), (skill.parent.name, target)


def test_skill_names_start_with_a_gerund() -> None:
    assert SKILLS and all(name.split("-")[0].endswith("ing") for name in SKILLS)


def test_the_plugin_name_is_spelled_out_in_as_few_places_as_possible() -> None:
    spelled = {
        path.relative_to(ROOT).as_posix()
        for path in TEXT
        if NAME in path.read_text() and not path.relative_to(ROOT).as_posix().startswith(NAMED_UNDER)
    }
    assert spelled <= NAMED_IN, spelled - NAMED_IN


def test_the_version_is_in_the_changelog() -> None:
    assert "## %s" % MANIFEST["version"] in (ROOT / "CHANGELOG.md").read_text()


def test_no_em_or_en_dashes() -> None:
    offenders = [p.relative_to(ROOT).as_posix() for p in TEXT if re.search("[\\u2013\\u2014]", p.read_text())]
    assert offenders == []


def test_prose_uses_canadian_spelling() -> None:
    american = re.compile(r"\b(behavior|color|center|favor|organiz\w+|analyz\w+|recogniz\w+|summariz\w+)\b", re.I)
    offenders = [
        (p.relative_to(ROOT).as_posix(), m.group(0)) for p in PROSE for m in american.finditer(p.read_text())
    ]
    assert offenders == []


def test_book_items_are_cited_by_number() -> None:
    """The book is cited as `item N`, never by an item's title in quotation marks."""
    quoted_title = re.compile(r"Item \d+[:.]?\s*[\"“]")
    offenders = [p.relative_to(ROOT).as_posix() for p in PROSE if quoted_title.search(p.read_text())]
    assert offenders == []


def test_every_rule_says_it_is_for_projects_built_for_java_25() -> None:
    """Installed with --user, a rule loads in every Java project, and parts are wrong below 25."""
    for name, text in RULES.items():
        applies = next(line for line in text.splitlines() if line.startswith("Applies when"))
        assert "built for Java 25" in applies and "earlier releases" in applies, name
