"""The shipped rule files' `paths`, held to the three layouts.

A file in a part has to get that part's rule, in Python, Go and Java, and a file that is
in no part has to get none. The matching is the test helper in globs.py, which
approximates what Claude Code does once the rules are installed.
"""

from __future__ import annotations

import pytest

import globs
from conftest import JAVA, ROOT

SHIPPED = {path.stem: globs.paths(path.read_text()) for path in sorted(ROOT.glob("rules/*.md"))}


def test_paths_reads_the_quoted_globs() -> None:
    text = "---\npaths:\n  - \"**/domain/**\"\n  - '**/internal/features/*/*.go'\nother: x\n---\n# Domain\n"
    assert globs.paths(text) == ("**/domain/**", "**/internal/features/*/*.go")
    assert globs.paths("# Plain\n\nBody.\n") == ()


@pytest.mark.parametrize(
    ("path", "patterns", "expected"),
    [
        ("src/domain/course.py", ("**/domain/**",), True),
        ("domain/course.py", ("**/domain/**",), True),
        ("src/subdomain/course.py", ("**/domain/**",), False),
        ("src/domain.py", ("**/domain/**",), False),
        ("src/app.py", ("**/app.py",), True),
        ("src/wrapper_app.py", ("**/app.py",), False),
        ("internal/features/f/urgency.go", ("**/internal/features/*/*.go",), True),
        ("internal/features/f/presentation/card.go", ("**/internal/features/*/*.go",), False),
        ("graph/course.graphqls", ("**/*.graphql", "**/*.graphqls"), True),
        ("graph/course.graphqls.bak", ("**/*.graphql", "**/*.graphqls"), False),
        ("src\\domain\\course.py", ("**/domain/**",), True),
    ],
)
def test_matches(path: str, patterns: tuple[str, ...], expected: bool) -> None:
    assert globs.matches(path, patterns) is expected


@pytest.mark.parametrize(
    ("path", "expected"),
    [
        ("src/domain/course.py", {"domain"}),
        ("src/infra/http.py", {"infra"}),
        ("src/presentation/course.py", {"presentation"}),
        ("src/presentation/schema.graphql", {"presentation"}),
        ("src/features/f/domain/urgency.py", {"domain", "features"}),
        ("src/features/f/infra/source.py", {"infra", "features"}),
        ("src/features/f/presentation/card.py", {"presentation", "features"}),
        ("src/features/f/notes.py", {"features"}),
        ("src/app.py", {"app"}),
        ("src/apps/course/main.py", {"app"}),
        ("tests/unit/test_course.py", set()),
        ("tools/check_config.py", set()),
        ("pyproject.toml", set()),
        ("internal/domain/course/course.go", {"domain"}),
        ("internal/infra/httpx/httpx.go", {"infra"}),
        ("internal/presentation/server/settings.go", {"presentation", "settings"}),
        ("internal/features/f/urgency.go", {"domain", "features"}),
        ("internal/features/f/presentation/card.go", {"presentation", "features"}),
        ("graph/course.resolvers.go", {"presentation"}),
        ("graph/course.graphqls", {"presentation"}),
        ("main.go", {"app"}),
        ("cmd/worker/main.go", {"app"}),
        ("tools/gen.go", set()),
        (JAVA + "/domain/course/Course.java", {"domain"}),
        (JAVA + "/infra/http/HttpProvider.java", {"infra"}),
        (JAVA + "/presentation/course/CourseDataFetcher.java", {"presentation"}),
        (JAVA + "/features/f/domain/Urgency.java", {"domain", "features"}),
        (JAVA + "/features/f/presentation/CourseCardDataFetcher.java", {"presentation", "features"}),
        (JAVA + "/App.java", {"app"}),
        (JAVA + "/AppConfig.java", {"app", "settings"}),
        ("src/test/java/com/acme/learn/ArchitectureCheck.java", set()),
        ("entrypoint", {"entrypoint"}),
        ("services/course/entrypoint", {"entrypoint"}),
        ("entrypoint.md", set()),
        ("docs/entrypoint/notes.md", set()),
        (".env", {"settings"}),
        (".env.example", {"settings"}),
        (".envs/course/staging.env", {"settings"}),
        ("src/features/f/domain/config.py", {"domain", "features", "settings"}),
        ("internal/features/f/config.go", {"domain", "features", "settings"}),
        (JAVA + "/infra/http/HttpSettings.java", {"infra", "settings"}),
        (JAVA + "/features/f/domain/CourseCardConfig.java", {"domain", "features", "settings"}),
        ("src/environment.py", set()),
        ("Dockerfile", {"image"}),
        ("Dockerfile.worker", {"image"}),
        ("dockerfiles/worker/Dockerfile", {"image"}),
        (".dockerignore", set()),
    ],
)
def test_the_shipped_rules_cover_each_layout(path: str, expected: set[str]) -> None:
    assert {name for name, patterns in SHIPPED.items() if globs.matches(path, patterns)} == expected
