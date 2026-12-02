"""Builds the schema the way the app does, with the providers' mocks in place of the real ones."""

from datetime import UTC, datetime
from pathlib import Path

from ariadne import make_executable_schema
from graphql import GraphQLSchema

from features.bookmarks.presentation.resolvers import bookmarks_resolvers
from features.course_card.domain.config import CourseCardConfig
from features.course_card.presentation.resolvers import course_card_resolvers
from features.waitlist.presentation.resolvers import waitlist_resolvers
from infra.clock_mock import FixedClock
from infra.http_mock import MockHttp
from presentation.course import course_resolvers
from presentation.schema import datetime_scalar, load_schemas

NOW = datetime(2026, 11, 26, 12, 0, tzinfo=UTC)
SRC = Path(__file__).parent.parent.parent / "src"


def schema_with(http: MockHttp) -> GraphQLSchema:
    clock = FixedClock(NOW)
    return make_executable_schema(
        load_schemas(SRC),
        datetime_scalar,
        course_resolvers(http),
        course_card_resolvers(clock, CourseCardConfig()),
        bookmarks_resolvers(http, clock),
        waitlist_resolvers(http, clock),
        convert_names_case=True,
    )
