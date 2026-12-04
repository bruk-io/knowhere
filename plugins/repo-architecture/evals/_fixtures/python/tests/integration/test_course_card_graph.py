from datetime import timedelta

from graphql import graphql

from infra.course import course_request
from infra.course_examples import course_answer
from infra.http_mock import MockHttp
from tests.integration.schema import NOW, schema_with


async def test_course_card_as_the_app_runs_it() -> None:
    http = MockHttp(responses={"/courses/1": course_answer("1", NOW + timedelta(minutes=3))})

    result = await graphql(
        schema_with(http), '{ course(id: "1") { id endsAt courseCard { priceLabel badge } } }'
    )

    assert result.errors is None
    assert result.data == {
        "course": {
            "id": "1",
            "endsAt": "2026-11-26T12:03:00+00:00",
            "courseCard": {"priceLabel": "$19.99", "badge": "Ending soon"},
        }
    }
    assert http.sent == [course_request("1")]
