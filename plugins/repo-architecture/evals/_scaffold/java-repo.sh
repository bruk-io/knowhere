#!/bin/bash
# Seeds the workspace with the Java example from evals/_fixtures/java: a DGS service about courses,
# laid out as domain, infra and presentation, with an enrolment mutation and no features.
# Usage, from a case's own scaffold.sh: bash "<this file>"
set -eu
fixtures="$(cd "$(dirname "$0")/.." && pwd)/_fixtures"
[ -d "$fixtures/java" ] || { echo "example repository not found: $fixtures/java" >&2; exit 1; }
cp -R "$fixtures/java/." .
chmod +x entrypoint
