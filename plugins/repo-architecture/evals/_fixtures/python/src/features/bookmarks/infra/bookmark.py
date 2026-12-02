"""How to reach the bookmarks service. Nothing shared offers this, so the feature keeps it."""

from infra.http import HttpRequest


def bookmark_request(course_id: str) -> HttpRequest:
    return HttpRequest(target="bookmarks", method="POST", path="/bookmarks", json={"course_id": course_id})
