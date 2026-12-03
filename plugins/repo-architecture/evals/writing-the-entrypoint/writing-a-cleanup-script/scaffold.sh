#!/bin/bash
# Seeds the workspace with the Python example service, which has the entrypoint and
# scripts/lib.sh.
set -eu
here="$(cd "$(dirname "$0")" && pwd)"
bash "$here/../../_scaffold/python-repo.sh"
