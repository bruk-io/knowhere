"""The HTTP provider's mock. It is the only stand-in a test needs for HTTP."""

from dataclasses import dataclass, field

from infra.http import HttpRequest, HttpResponse


@dataclass
class MockHttp:
    """Answers each path from a table and records what was sent."""

    responses: dict[str, HttpResponse]
    sent: list[HttpRequest] = field(default_factory=list)

    async def send(self, request: HttpRequest) -> HttpResponse:
        self.sent.append(request)
        return self.responses[request.path]
