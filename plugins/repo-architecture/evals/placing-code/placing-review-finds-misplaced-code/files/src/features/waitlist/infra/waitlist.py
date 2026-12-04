"""How to reach the waitlist service. Nothing shared offers this, so the feature keeps it."""

from collections.abc import Mapping

from infra.http import HttpRequest, HttpResponse


def seat_hold_request(course_id: str) -> HttpRequest:
    return HttpRequest(target="waitlist", method="GET", path=f"/holds/{course_id}")


def claim_request(course_id: str) -> HttpRequest:
    return HttpRequest(target="waitlist", method="POST", path="/claims", json={"course_id": course_id})


def parse_seat_hold(response: HttpResponse) -> Mapping[str, object]:
    return response.json
