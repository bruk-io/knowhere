"""Loading the schema files and the scalars every consumer sees."""

from datetime import datetime
from pathlib import Path

from ariadne import ScalarType

datetime_scalar = ScalarType("DateTime", serializer=datetime.isoformat)


def load_schemas(source_root: Path) -> list[str]:
    """Read every schema file under the source tree.

    Raises:
        OSError: A schema file could not be read.
    """
    return [path.read_text() for path in sorted(source_root.rglob("schema.graphql"))]
