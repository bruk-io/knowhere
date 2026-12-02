"""The course card feature's decisions."""

from datetime import datetime
from enum import Enum, auto

from domain.course import Course
from features.course_card.domain.config import CourseCardConfig


class Urgency(Enum):
    NONE = auto()
    ENDING_SOON = auto()
    ENDED = auto()


def urgency(course: Course, now: datetime, config: CourseCardConfig) -> Urgency:
    if course.ends_at <= now:
        return Urgency.ENDED
    if course.ends_at - now < config.ending_soon_after:
        return Urgency.ENDING_SOON
    return Urgency.NONE
