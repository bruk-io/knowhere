"""How a course card looks to a consumer."""

from dataclasses import dataclass
from datetime import datetime
from typing import assert_never

from domain.course import Course
from features.course_card.domain.config import CourseCardConfig
from features.course_card.domain.urgency import Urgency, urgency


@dataclass(frozen=True, slots=True)
class CourseCard:
    price_label: str
    badge: str | None


def to_card(course: Course, now: datetime, config: CourseCardConfig) -> CourseCard:
    return CourseCard(
        price_label=f"${course.price_cents / 100:.2f}",
        badge=_badge(urgency(course, now, config)),
    )


def _badge(level: Urgency) -> str | None:
    match level:
        case Urgency.ENDED:
            return "Ended"
        case Urgency.ENDING_SOON:
            return "Ending soon"
        case Urgency.NONE:
            return None
        case _ as unreachable:
            assert_never(unreachable)
