"""The app: it reads the environment, binds implementations, and builds the server."""

import os
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path

from ariadne import make_executable_schema
from ariadne.asgi import GraphQL

from infra.http_client import HttpClient, HttpSettings, parse_http_settings
from presentation.course import course_resolvers
from presentation.schema import datetime_scalar, load_schemas


@dataclass(frozen=True, slots=True)
class Settings:
    http: HttpSettings


def parse_settings(raw: Mapping[str, str]) -> Settings:
    """Run every owner's parser and report every problem at once.

    Raises:
        ValueError: One or more settings are wrong. The message lists all of them.
    """
    problems: list[str] = []

    def parsed[T](parser: Callable[[Mapping[str, str]], T]) -> T | None:
        try:
            return parser(raw)
        except ValueError as problem:
            problems.append(str(problem))
            return None

    http = parsed(parse_http_settings)
    if http is None:
        raise ValueError("\n".join(problems))
    return Settings(http=http)


def create_app(raw: Mapping[str, str]) -> GraphQL:
    settings = parse_settings(raw)
    http = HttpClient(settings.http)
    schema = make_executable_schema(
        load_schemas(Path(__file__).parent),
        datetime_scalar,
        course_resolvers(http),
        convert_names_case=True,
    )
    return GraphQL(schema)


def from_environment() -> GraphQL:
    return create_app(os.environ)
