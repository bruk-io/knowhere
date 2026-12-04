"""The waitlist feature's seat hold."""

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True, slots=True)
class SeatHold:
    course_id: str
    hold_expires_at: datetime
    seats_left: int


def seat_hold(record: Mapping[str, object]) -> SeatHold:
    """Make a seat hold from the waitlist service's record.

    Raises:
        KeyError: The record is missing a field.
        ValueError: A field cannot be read as its type.
    """
    return SeatHold(
        course_id=str(record["course_id"]),
        hold_expires_at=datetime.fromisoformat(str(record["hold_expires_at"])),
        seats_left=int(str(record["seats_left"])),
    )
