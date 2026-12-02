"""Example answers from the courses service. Tests of any feature use these."""

from datetime import datetime

from infra.http import HttpResponse


def course_answer(course_id: str, end_time: datetime) -> HttpResponse:
    body = {"id": course_id, "price": {"amount": 1999, "currency": "USD"}, "end_time": end_time.isoformat()}
    return HttpResponse(200, body)
