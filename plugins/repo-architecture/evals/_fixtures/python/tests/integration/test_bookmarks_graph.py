from datetime import timedelta

from graphql import graphql

from features.bookmarks.infra.bookmark import bookmark_request
from infra.course import course_request
from infra.course_examples import course_answer
from infra.http import HttpResponse
from infra.http_mock import MockHttp
from tests.integration.schema import NOW, schema_with

BOOKMARK = 'mutation { bookmarkCourse(id: "1") { bookmarked reason } }'


async def test_a_running_course_is_fetched_then_bookmarked() -> None:
    http = MockHttp(
        responses={
            "/courses/1": course_answer("1", NOW + timedelta(hours=1)),
            "/bookmarks": HttpResponse(201, {}),
        }
    )

    result = await graphql(schema_with(http), BOOKMARK)

    assert result.data == {"bookmarkCourse": {"bookmarked": True, "reason": None}}
    assert http.sent == [course_request("1"), bookmark_request("1")]


async def test_an_ended_course_is_refused_and_nothing_is_written() -> None:
    http = MockHttp(responses={"/courses/1": course_answer("1", NOW - timedelta(hours=1))})

    result = await graphql(schema_with(http), BOOKMARK)

    assert result.data == {"bookmarkCourse": {"bookmarked": False, "reason": "the course has ended"}}
    assert http.sent == [course_request("1")]
