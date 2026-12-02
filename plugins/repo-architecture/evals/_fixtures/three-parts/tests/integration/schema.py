"""Builds the schema the way the app does, with the providers' mocks in place of the real ones."""

from datetime import UTC, datetime
from pathlib import Path

from ariadne import make_executable_schema
from graphql import GraphQLSchema

from infra.http_mock import MockHttp
from presentation.course import course_resolvers
from presentation.schema import datetime_scalar, load_schemas

NOW = datetime(2026, 11, 26, 12, 0, tzinfo=UTC)
SRC = Path(__file__).parent.parent.parent / "src"


def schema_with(http: MockHttp) -> GraphQLSchema:
    return make_executable_schema(
        load_schemas(SRC),
        datetime_scalar,
        course_resolvers(http),
        convert_names_case=True,
    )
