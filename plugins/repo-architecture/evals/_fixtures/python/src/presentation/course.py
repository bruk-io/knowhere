"""The platform's resolver for Query.course."""

from ariadne import QueryType

from domain.course import Course, course
from infra.course import course_request, parse_course
from infra.http import Http


def course_resolvers(http: Http) -> QueryType:
    """Build the resolvers for the course fields. The app passes the provider in."""
    query = QueryType()

    async def resolve_course(_parent: object, _info: object, id: str) -> Course:
        data = parse_course(await http.send(course_request(id)))
        return course(data.id, data.price_amount, data.currency, data.end_time)

    query.set_field("course", resolve_course)
    return query
