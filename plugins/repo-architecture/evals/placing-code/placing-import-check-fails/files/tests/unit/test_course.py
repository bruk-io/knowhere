from datetime import UTC, datetime

import pytest

from domain.course import Course, course
from infra.course import CourseData, parse_course
from infra.course_examples import course_answer

END = datetime(2026, 11, 26, 12, 0, tzinfo=UTC)


def test_the_parser_reads_the_answer_in_the_service_terms() -> None:
    assert parse_course(course_answer("1", END)) == CourseData("1", 1999, "USD", END)


def test_a_course_is_made_from_the_facts() -> None:
    assert course(CourseData("1", 1999, "USD", END)) == Course("1", 1999, END)


def test_an_unsupported_currency_is_refused() -> None:
    with pytest.raises(ValueError, match="unsupported currency"):
        course(CourseData("1", 1999, "CAD", END))
