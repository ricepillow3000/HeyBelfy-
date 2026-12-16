#!/bin/bash
set -uo pipefail
second=0
grep -Eq '"stop_hook_active"[[:space:]]*:[[:space:]]*true' && second=1
cd "${CLAUDE_PROJECT_DIR:-.}" || exit 0
log="$(mktemp)"
trap 'rm -f "$log"' EXIT
{ python3 -m pytest -q docs/tests brand/tests .github/scripts && (cd sim/python && python3 -m pytest -q) && (cd site && node --test tests/*.test.mjs); } >"$log" 2>&1 && exit 0
if [ "$second" -eq 1 ]; then
  first="$(grep -m1 -E 'FAILED|not ok|Error' "$log" || grep -v '^[[:space:]]*$' "$log" | tail -n 1)"
  python3 -c 'import json,sys; print(json.dumps({"systemMessage": "⚠ checks still red: " + sys.argv[1][:300]}))' "${first:-see the test output}"
  exit 0
fi
tail -n 60 "$log" >&2
echo "My checks failed (the same suites CI runs). Read the first red line above, fix that cause, then finish. If a module is missing, install CI's pins from .github/workflows/agent-automerge.yml." >&2
exit 2
