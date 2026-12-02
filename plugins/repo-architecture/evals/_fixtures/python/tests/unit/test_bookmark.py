from datetime import UTC, datetime, timedelta

from domain.course import Course
from features.bookmarks.domain.bookmark import Bookmark, Refused, decide_bookmark

NOW = datetime(2026, 11, 26, 12, 0, tzinfo=UTC)


def test_a_running_course_can_be_bookmarked() -> None:
    assert decide_bookmark(Course("1", 1999, NOW + timedelta(hours=1)), NOW) == Bookmark("1")


def test_an_ended_course_is_refused() -> None:
    assert decide_bookmark(Course("1", 1999, NOW - timedelta(hours=1)), NOW) == Refused(
        "the course has ended"
    )
