"""The bookmarks feature's decision: may this course be bookmarked?"""

from dataclasses import dataclass
from datetime import datetime

from domain.course import Course


@dataclass(frozen=True, slots=True)
class Bookmark:
    course_id: str


@dataclass(frozen=True, slots=True)
class Refused:
    reason: str


type BookmarkDecision = Bookmark | Refused


def decide_bookmark(course: Course, now: datetime) -> BookmarkDecision:
    if course.ends_at <= now:
        return Refused("the course has ended")
    return Bookmark(course.id)
