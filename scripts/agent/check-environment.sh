#!/usr/bin/env bash
set -euo pipefail
root=$(git rev-parse --show-toplevel)
cd "$root"
printf 'Root: %s\n' "$root"
git branch --show-current
git rev-parse HEAD
printf 'Tracked/untracked status (summary):\n'
git status --short | awk '{n++} END {printf "%d status entries\n",n}'
for tool in git python3 node npm bench docker; do
  if command -v "$tool" >/dev/null 2>&1; then printf '%s: available\n' "$tool"; else printf '%s: not on PATH\n' "$tool"; fi
done
for p in graphify-out/graph.json graphify-out/wiki/index.md frontend/graphify-out/graph.json frontend/package.json frontend/node_modules; do
  if [[ -e "$p" ]]; then printf '%s: present\n' "$p"; else printf '%s: absent\n' "$p"; fi
done
