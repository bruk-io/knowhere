"""Platform domain: the course every feature sees, and how one is made."""

from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True, slots=True)
class Course:
    id: str
    price_cents: int
    ends_at: datetime


def course(course_id: str, price_amount: int, currency: str, ends_at: datetime) -> Course:
    """Make a course from the facts about it.

    Raises:
        ValueError: The price is in a currency the platform does not support.
    """
    if currency != "USD":
        raise ValueError(f"unsupported currency {currency}")
    return Course(id=course_id, price_cents=price_amount, ends_at=ends_at)
