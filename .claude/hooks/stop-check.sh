#!/bin/bash
set -uo pipefail
grep -Eq '"stop_hook_active"[[:space:]]*:[[:space:]]*true' && exit 0
cd "${CLAUDE_PROJECT_DIR:-.}" || exit 0
log="$(mktemp)"
trap 'rm -f "$log"' EXIT
if ! { python3 -m pytest -q docs/tests brand/tests .github/scripts && (cd sim/python && python3 -m pytest -q) && (cd site && node --test tests/*.test.mjs); } >"$log" 2>&1; then
  tail -n 60 "$log" >&2
  echo "My checks failed (the same suites CI runs). Read the first red line above, fix that cause, then finish. If a module is missing, install CI's pins from .github/workflows/agent-automerge.yml." >&2
  exit 2
fi
