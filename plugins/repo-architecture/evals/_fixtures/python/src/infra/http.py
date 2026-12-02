"""The HTTP provider's records and its interface. Other code describes requests with these."""

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True, slots=True)
class HttpRequest:
    """One call. The target is a logical name, and the provider's settings map it to an address."""

    target: str
    method: str
    path: str
    json: Mapping[str, object] | None = None


@dataclass(frozen=True, slots=True)
class HttpResponse:
    status: int
    json: Mapping[str, object]


class Http(Protocol):
    """Performs the requests that other code describes. The app binds the implementation."""

    async def send(self, request: HttpRequest) -> HttpResponse: ...
