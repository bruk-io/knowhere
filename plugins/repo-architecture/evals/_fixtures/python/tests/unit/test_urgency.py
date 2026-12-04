from datetime import UTC, datetime, timedelta

from domain.course import Course
from features.course_card.domain.config import CourseCardConfig
from features.course_card.domain.urgency import Urgency, urgency

NOW = datetime(2026, 11, 26, 12, 0, tzinfo=UTC)


def ending(after: timedelta) -> Course:
    return Course("1", 1999, ends_at=NOW + after)


def test_ending_soon() -> None:
    assert urgency(ending(timedelta(minutes=3)), NOW, CourseCardConfig()) is Urgency.ENDING_SOON


def test_not_ending_soon() -> None:
    assert urgency(ending(timedelta(hours=1)), NOW, CourseCardConfig()) is Urgency.NONE


def test_already_ended() -> None:
    assert urgency(ending(-timedelta(hours=2)), NOW, CourseCardConfig()) is Urgency.ENDED


def test_the_threshold_is_a_setting() -> None:
    patient = CourseCardConfig(ending_soon_after=timedelta(minutes=1))
    assert urgency(ending(timedelta(minutes=3)), NOW, patient) is Urgency.NONE
