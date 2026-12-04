"""How the answer to a seat claim looks to a consumer."""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class ClaimResult:
    claimed: bool
    reason: str | None
