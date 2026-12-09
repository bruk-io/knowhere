#!/usr/bin/env bash
# Builds helper/helper.mjs and demo/counter.html from their sources.
# Needs bun, and `npm install` run once next to this script.
set -euo pipefail

build=$(cd "$(dirname "$0")" && pwd)
mod=$(dirname "$build")

bun build "$build/src/helper.ts" --target=node --format=esm --external canvas --minify-whitespace \
  --outfile="$mod/helper/helper.mjs"

# jsdom finds its synchronous-XHR worker by a path the bundler bakes in from
# this build folder. Sync XHR starts a process, which the helper's permission
# flags refuse anyway, so the helper ships without it.
node -e '
  const fs = require("fs"); const file = process.argv[1]
  const text = fs.readFileSync(file, "utf8")
  const fixed = text.replace(/__require\.resolve\("[^"]*xhr-sync-worker\.js"\)/, "null")
  if (fixed === text) throw new Error("xhr-sync-worker path not found: check the jsdom bundle")
  fs.writeFileSync(file, fixed)
' "$mod/helper/helper.mjs"

if grep -q "$build" "$mod/helper/helper.mjs"; then
  echo "build.sh: the bundle still names $build" >&2
  exit 1
fi

bun build "$build/src/page.ts" --target=browser --format=esm --minify --outfile="$build/dist/page.js"
node "$build/page-html.mjs" "$build/dist/page.js" > "$mod/demo/counter.html"
