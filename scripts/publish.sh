#!/usr/bin/env bash
# Publish the eDocs site.
#
# GitHub Pages serves this repo's main branch as-is (no build, no runners):
# publishing IS pushing. This script is the local pipeline — it runs the
# guardrails first and only pushes when the site is clean.
#
#   bash scripts/publish.sh            # check, then push main
#   bash scripts/publish.sh --check    # checks only, no push
set -euo pipefail
cd "$(dirname "$0")/.."

python3 scripts/check_site.py

if [ "${1:-}" = "--check" ]; then
  echo "check-only: nothing pushed"
  exit 0
fi

git push origin main
echo "published: https://eyalezer.github.io/eDocs/ (live within a minute)"