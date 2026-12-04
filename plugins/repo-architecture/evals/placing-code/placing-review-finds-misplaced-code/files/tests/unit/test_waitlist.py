from datetime import timedelta

from graphql import graphql

from features.waitlist.infra.waitlist import claim_request, seat_hold_request
from infra.http import HttpResponse
from infra.http_mock import MockHttp
from tests.integration.schema import NOW, schema_with

CLAIM = 'mutation { claimSeat(id: "1") { claimed reason } }'


def hold(expires_in: timedelta, seats_left: int) -> HttpResponse:
    record = {"course_id": "1", "hold_expires_at": (NOW + expires_in).isoformat(), "seats_left": seats_left}
    return HttpResponse(200, record)


async def test_a_held_seat_is_claimed() -> None:
    http = MockHttp(responses={"/holds/1": hold(timedelta(hours=1), 3), "/claims": HttpResponse(201, {})})

    result = await graphql(schema_with(http), CLAIM)

    assert result.data == {"claimSeat": {"claimed": True, "reason": None}}
    assert http.sent == [seat_hold_request("1"), claim_request("1")]


async def test_no_seats_left_is_refused() -> None:
    http = MockHttp(responses={"/holds/1": hold(timedelta(hours=1), 0)})

    result = await graphql(schema_with(http), CLAIM)

    assert result.data == {"claimSeat": {"claimed": False, "reason": "no seats left"}}


async def test_a_hold_about_to_expire_is_refused() -> None:
    http = MockHttp(responses={"/holds/1": hold(timedelta(minutes=5), 3)})

    result = await graphql(schema_with(http), CLAIM)

    assert result.data == {"claimSeat": {"claimed": False, "reason": "the hold is about to expire"}}
    assert http.sent == [seat_hold_request("1")]
