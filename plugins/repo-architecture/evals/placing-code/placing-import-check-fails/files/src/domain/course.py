"""Platform domain: the course every feature sees, and how one is made."""

from dataclasses import dataclass
from datetime import datetime

from infra.course import CourseData


@dataclass(frozen=True, slots=True)
class Course:
    id: str
    price_cents: int
    ends_at: datetime


def course(data: CourseData) -> Course:
    """Make a course from what the courses service said about it.

    Raises:
        ValueError: The price is in a currency the platform does not support.
    """
    if data.currency != "USD":
        raise ValueError(f"unsupported currency {data.currency}")
    return Course(id=data.id, price_cents=data.price_amount, ends_at=data.end_time)
