#!/usr/bin/env bash
# Checks the import rules that the compiler does not. Each failure says which
# rule it breaks and why the rule exists.
set -euo pipefail

module="example.com/learn"

go list -f '{{.ImportPath}} {{join .Imports " "}}' ./... | awk -v m="$module" '
function fail(pkg, dep, why) { printf "%s imports %s\n  %s\n", pkg, dep, why; broken = 1 }
function feature(path,   rest) {
  if (index(path, m "/internal/features/") != 1) return ""
  rest = substr(path, length(m "/internal/features/") + 1)
  sub(/\/.*/, "", rest)
  return rest
}
function is_domain(path) {
  return path ~ ("^" m "/internal/domain(/|$)") || path ~ ("^" m "/internal/features/[^/]+$")
}
function is_infra(path) {
  return path ~ ("^" m "/internal/infra(/|$)") || path ~ ("^" m "/internal/features/[^/]+/infra(/|$)")
}
function is_presentation(path) {
  return path ~ ("^" m "/internal/presentation(/|$)") || path ~ ("^" m "/internal/features/[^/]+/presentation(/|$)") || path ~ ("^" m "/graph(/|$)")
}
{
  pkg = $1
  for (i = 2; i <= NF; i++) {
    dep = $i
    if (feature(pkg) != "" && feature(dep) != "" && feature(pkg) != feature(dep))
      fail(pkg, dep, "rule 1: no feature imports a peer, so a feature can change or go without touching another")
    if (feature(pkg) == "" && pkg ~ ("^" m "/internal/") && feature(dep) != "")
      fail(pkg, dep, "rule 1: the platform never imports a feature, so features stay removable")
    if (is_domain(pkg) && (is_infra(dep) || is_presentation(dep)))
      fail(pkg, dep, "rule 3: domain imports only domain, so it never learns where its data comes from")
    if (is_infra(pkg) && (is_domain(dep) || is_presentation(dep)))
      fail(pkg, dep, "rule 3: infra imports only infra, so it hands back what the source said and nothing more")
    if (is_domain(pkg) && (dep == "net/http" || dep == "database/sql" || dep == "os"))
      fail(pkg, dep, "rule 4: domain is pure, so it performs nothing and reads no environment")
  }
}
END { if (broken) exit 1; print "import rules hold" }
'
