"""A test-only reading of a rule file's `paths`, and of which files they match.

Claude Code loads the rules once `scripts/install` has copied them into a
`.claude/rules/` folder, and it does the matching. Nothing in the plugin does. This
helper approximates that matching so the tests can hold each shipped rule's globs to
the three language layouts.

`glob_to_regex` and `matches` are taken from the philosophy plugin's hooks/context.py in
this repository. They are an approximation of Claude Code's own glob matching, not a
copy of it.
"""

from __future__ import annotations

import re


def paths(text: str) -> tuple[str, ...]:
    """Read the globs from a rule file's `paths` frontmatter, one `- "glob"` per line."""
    found: list[str] = []
    if text.startswith("---\n") and "\n---\n" in text[4:]:
        listing = False
        for line in text[4:].split("\n---\n", 1)[0].splitlines():
            if line.split(":", 1)[0] == "paths":
                listing = True
            elif listing and line.lstrip().startswith("- "):
                found.append(line.lstrip()[2:].strip().strip("\"'"))
            else:
                listing = False
    return tuple(found)


def glob_to_regex(glob: str) -> str:
    """Translate a rule glob into a regex that matches a whole POSIX path.

    `**/` matches any number of directories (including none), `**` matches anything,
    `*` matches within one path segment, and `?` matches one character.
    """
    out = []
    i = 0
    while i < len(glob):
        if glob.startswith("**/", i):
            out.append("(?:.*/)?")
            i += 3
        elif glob.startswith("**", i):
            out.append(".*")
            i += 2
        elif glob[i] == "*":
            out.append("[^/]*")
            i += 1
        elif glob[i] == "?":
            out.append("[^/]")
            i += 1
        else:
            out.append(re.escape(glob[i]))
            i += 1
    return "".join(out)


def matches(path: str, globs: tuple[str, ...]) -> bool:
    """Say whether a path matches any glob. A relative glob may match at any depth."""
    posix = path.replace("\\", "/")
    return any(re.fullmatch("(?:.*/)?" + glob_to_regex(glob), posix) for glob in globs)
