"""How the answer to a bookmark request looks to a consumer."""

from dataclasses import dataclass
from typing import assert_never

from features.bookmarks.domain.bookmark import Bookmark, BookmarkDecision, Refused


@dataclass(frozen=True, slots=True)
class BookmarkResult:
    bookmarked: bool
    reason: str | None


def to_result(decision: BookmarkDecision) -> BookmarkResult:
    match decision:
        case Bookmark():
            return BookmarkResult(bookmarked=True, reason=None)
        case Refused(reason=reason):
            return BookmarkResult(bookmarked=False, reason=reason)
        case _ as unreachable:
            assert_never(unreachable)
