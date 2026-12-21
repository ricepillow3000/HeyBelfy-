#!/bin/bash
set -uo pipefail
git rev-parse -q --verify MERGE_HEAD >/dev/null && exec git commit "$@"
before="$(git rev-parse -q --verify HEAD)"
err="$(mktemp)"
trap 'rm -f "$err"' EXIT
{ git commit "$@" 2>&1 1>&3 | tee "$err" >&2; } 3>&1
status=${PIPESTATUS[0]}
[ "$status" -eq 0 ] || exit "$status"
[ "$(git rev-parse -q --verify HEAD)" != "$before" ] || exit 0
if ! grep -q '^coin: ' "$err"; then
  if [ -n "$before" ]; then git reset -q --soft "$before"; else git update-ref -d HEAD; fi
  echo "No coin flip ran on that commit (no commit-msg hook, or --no-verify), so I took it back. Your changes are still staged. Run .claude/hooks/session-start.sh to put the coin hook in, then commit again without --no-verify." >&2
  exit 1
fi
