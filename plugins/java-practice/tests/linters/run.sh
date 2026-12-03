#!/usr/bin/env bash
# Runs the linter tests on JDK 25: compile (javac lint + Error Prone), PMD, Checkstyle,
# SpotBugs, then the checker. Exits non-zero if any tool's behaviour differs from
# expected.tsv. Extra arguments go to Maven (for example -o for offline).
set -euo pipefail
cd "$(dirname "$0")"
export JAVA_HOME="${JAVA_HOME_25:-${JAVA_HOME:-/usr/lib/jvm/java-25-openjdk-amd64}}"
MVN="${MVN:-$(command -v mvn || echo /opt/maven/bin/mvn)}"
exec "$MVN" -B -q clean verify "$@"
