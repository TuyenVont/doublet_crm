#!/usr/bin/env bash
set -euo pipefail
usage() { echo 'Usage: verify.sh frontend tests/file.test.mjs [...] | frontend-all | build | backend --approved-qa SITE MODULE | backend-all --approved-qa SITE' >&2; exit 2; }
root=$(git rev-parse --show-toplevel)
[[ -f "$root/frontend/package.json" ]] || { echo 'Not a DoubleT CRM checkout' >&2; exit 2; }
mode=${1:-}; [[ -n "$mode" ]] || usage; shift
case "$mode" in
  frontend)
    (($# > 0)) || usage
    cd "$root/frontend"
    for f in "$@"; do [[ "$f" == tests/*.test.mjs && "$f" != *..* && -f "$f" ]] || usage; done
    node --test "$@" ;;
  frontend-all)
    (($# == 0)) || usage
    cd "$root/frontend"; shopt -s nullglob; files=(tests/*.test.mjs); ((${#files[@]})) || usage
    node --test "${files[@]}" ;;
  build)
    (($# == 0)) || usage
    cd "$root/frontend"; npm run build ;;
  backend|backend-all)
    [[ ${1:-} == --approved-qa ]] || usage
    site=${2:-}; [[ "$site" =~ ^(qa-|baseline-qa-|test-)[A-Za-z0-9.-]+$ ]] || { echo 'Refusing non-QA site name' >&2; exit 2; }
    [[ "$site" != *..* ]] || usage
    benchdir=$(cd "$root/../.." && pwd)
    [[ -f "$benchdir/sites/$site/site_config.json" && -d "$benchdir/apps/doublet_crm" ]] || { echo 'Run inside the verified Bench checkout containing the approved QA site' >&2; exit 2; }
    cd "$benchdir"
    if [[ "$mode" == backend ]]; then
      (($# == 3)) || usage; module=$3
      [[ "$module" =~ ^doublet_crm\.[A-Za-z0-9_.]+$ && "$module" != *..* ]] || usage
      bench --site "$site" run-tests --app doublet_crm --module "$module"
    else
      (($# == 2)) || usage
      bench --site "$site" run-tests --app doublet_crm
    fi ;;
  *) usage ;;
esac
