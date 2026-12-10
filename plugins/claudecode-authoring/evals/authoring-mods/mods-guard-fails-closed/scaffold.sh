#!/bin/bash
# A mod with an empty hooks module, so the case starts from the file its prompt names.
set -eu
bash "$(dirname "$0")/../../_scaffold/plugin-manifest.sh" env-guard
mkdir -p hooks
printf '{ "modules": ["./register.ts"] }\n' > hooks/hooks.json
cat > hooks/register.ts <<'TS'
import type { Register } from 'claude-code'

export const register: Register = on => {}
TS
