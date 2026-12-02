"""The bookmarks feature's resolver for Mutation.bookmarkCourse."""

from ariadne import MutationType

from domain.course import course
from features.bookmarks.domain.bookmark import Bookmark, decide_bookmark
from features.bookmarks.infra.bookmark import bookmark_request
from features.bookmarks.presentation.result import BookmarkResult, to_result
from infra.clock import Clock
from infra.course import course_request, parse_course
from infra.http import Http


def bookmarks_resolvers(http: Http, clock: Clock) -> MutationType:
    """Build the resolvers the feature adds. The app passes the providers in."""
    mutation = MutationType()

    async def resolve_bookmark_course(_parent: object, _info: object, id: str) -> BookmarkResult:
        data = parse_course(await http.send(course_request(id)))
        wanted = course(data.id, data.price_amount, data.currency, data.end_time)
        decision = decide_bookmark(wanted, clock.now())
        if isinstance(decision, Bookmark):
            await http.send(bookmark_request(decision.course_id))
        return to_result(decision)

    mutation.set_field("bookmarkCourse", resolve_bookmark_course)
    return mutation
