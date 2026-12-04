"""The HTTP provider. It is the only code that performs an HTTP call."""

from collections.abc import Mapping
from dataclasses import dataclass

import httpx

from infra.http import HttpRequest, HttpResponse

_TARGET_PREFIX = "HTTP_TARGETS_"


@dataclass(frozen=True, slots=True)
class HttpSettings:
    targets: Mapping[str, str]
    timeout_s: float = 2.0


def parse_http_settings(raw: Mapping[str, str]) -> HttpSettings:
    """Read the provider's settings from raw environment values.

    Raises:
        ValueError: HTTP_TIMEOUT_S is not a number, or no target is set.
    """
    targets = {
        name.removeprefix(_TARGET_PREFIX).lower(): url
        for name, url in raw.items()
        if name.startswith(_TARGET_PREFIX)
    }
    if not targets:
        raise ValueError("no HTTP target is set: expected a variable such as HTTP_TARGETS_COURSES")
    try:
        timeout_s = float(raw.get("HTTP_TIMEOUT_S", "2"))
    except ValueError:
        raise ValueError("HTTP_TIMEOUT_S is not a number of seconds") from None
    return HttpSettings(targets=targets, timeout_s=timeout_s)


@dataclass(frozen=True, slots=True)
class HttpClient:
    settings: HttpSettings

    async def send(self, request: HttpRequest) -> HttpResponse:
        """Perform one request.

        Raises:
            KeyError: The request names a target that has no address.
            httpx.HTTPError: The call failed.
        """
        url = self.settings.targets[request.target] + request.path
        async with httpx.AsyncClient(timeout=self.settings.timeout_s) as client:
            response = await client.request(request.method, url, json=request.json)
        return HttpResponse(status=response.status_code, json=response.json())
