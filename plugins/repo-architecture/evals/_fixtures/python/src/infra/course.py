"""How to reach courses. It describes the request and reads the answer in the service's terms."""

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime

from infra.http import HttpRequest, HttpResponse


@dataclass(frozen=True, slots=True)
class CourseData:
    """What the courses service says about a course."""

    id: str
    price_amount: int
    currency: str
    end_time: datetime


def course_request(course_id: str) -> HttpRequest:
    return HttpRequest(target="courses", method="GET", path=f"/courses/{course_id}")


def parse_course(response: HttpResponse) -> CourseData:
    """Read the service's answer.

    Raises:
        KeyError: The response is missing a field.
        TypeError: The price is not an object.
        ValueError: A field cannot be read as its type.
    """
    body = response.json
    price = body["price"]
    if not isinstance(price, Mapping):
        raise TypeError("price is not an object")
    return CourseData(
        id=str(body["id"]),
        price_amount=int(str(price["amount"])),
        currency=str(price["currency"]),
        end_time=datetime.fromisoformat(str(body["end_time"])),
    )
