"""The waitlist feature's resolver for Mutation.claimSeat."""

from datetime import timedelta

from ariadne import MutationType

from features.waitlist.domain.waitlist import seat_hold
from features.waitlist.infra.waitlist import claim_request, parse_seat_hold, seat_hold_request
from features.waitlist.presentation.result import ClaimResult
from infra.clock import Clock
from infra.http import Http


def waitlist_resolvers(http: Http, clock: Clock) -> MutationType:
    """Build the resolvers the feature adds. The app passes the providers in."""
    mutation = MutationType()

    async def resolve_claim_seat(_parent: object, _info: object, id: str) -> ClaimResult:
        hold = seat_hold(parse_seat_hold(await http.send(seat_hold_request(id))))
        if hold.seats_left == 0:
            return ClaimResult(claimed=False, reason="no seats left")
        if hold.hold_expires_at - clock.now() < timedelta(minutes=15):
            return ClaimResult(claimed=False, reason="the hold is about to expire")
        await http.send(claim_request(hold.course_id))
        return ClaimResult(claimed=True, reason=None)

    mutation.set_field("claimSeat", resolve_claim_seat)
    return mutation
