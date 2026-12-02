#!/bin/bash
# Seeds the workspace with the Java example service.
set -eu
here="$(cd "$(dirname "$0")" && pwd)"
bash "$here/../../_scaffold/java-repo.sh"
