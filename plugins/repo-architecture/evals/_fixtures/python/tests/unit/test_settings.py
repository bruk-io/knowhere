import pytest

from app import parse_settings


def test_every_problem_is_reported_at_once() -> None:
    with pytest.raises(ValueError) as problems:
        parse_settings({"COURSE_CARD_ENDING_SOON_AFTER_S": "soon"})

    assert str(problems.value).splitlines() == [
        "no HTTP target is set: expected a variable such as HTTP_TARGETS_COURSES",
        "COURSE_CARD_ENDING_SOON_AFTER_S is not a whole number of seconds",
    ]
