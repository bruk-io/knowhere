#!/bin/bash
# Seeds the workspace with the example service, then lays this case's own files over it.
set -eu
here="$(cd "$(dirname "$0")" && pwd)"
bash "$here/../../_scaffold/python-repo.sh"
[ -d "$here/files" ] && cp -R "$here/files/." .
