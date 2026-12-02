"""The course card feature's settings: shape, default and parser."""

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import timedelta


@dataclass(frozen=True, slots=True)
class CourseCardConfig:
    ending_soon_after: timedelta = timedelta(minutes=5)


def parse_course_card_config(raw: Mapping[str, str]) -> CourseCardConfig:
    """Read the settings from raw environment values.

    Raises:
        ValueError: COURSE_CARD_ENDING_SOON_AFTER_S is not a whole number of seconds.
    """
    seconds = raw.get("COURSE_CARD_ENDING_SOON_AFTER_S")
    if seconds is None:
        return CourseCardConfig()
    try:
        return CourseCardConfig(ending_soon_after=timedelta(seconds=int(seconds)))
    except ValueError:
        raise ValueError("COURSE_CARD_ENDING_SOON_AFTER_S is not a whole number of seconds") from None
