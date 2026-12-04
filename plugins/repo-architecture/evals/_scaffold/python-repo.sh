#!/bin/bash
# Seeds the workspace with the example service from evals/_fixtures/python: a Python
# GraphQL service laid out as domain, infra and presentation, with two features.
# With the argument `three-parts` the features are taken out again, which leaves the
# same service the way a single team would have it.
# Usage, from a case's own scaffold.sh: bash "<this file>" [three-parts]
set -eu
fixtures="$(cd "$(dirname "$0")/.." && pwd)/_fixtures"
[ -d "$fixtures/python" ] || { echo "example repository not found: $fixtures/python" >&2; exit 1; }
cp -R "$fixtures/python/." .
if [ "${1:-}" = three-parts ]; then
  rm -rf src/features
  rm -f tests/unit/test_bookmark.py tests/unit/test_urgency.py
  rm -f tests/integration/test_bookmarks_graph.py tests/integration/test_course_card_graph.py
  cp -R "$fixtures/three-parts/." .
fi
chmod +x entrypoint
