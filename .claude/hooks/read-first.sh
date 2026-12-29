#!/bin/bash
input="$(cat)"
for py in python "py -3"; do
  printf '%s' "$input" | $py "$(dirname "$0")/read-first.py"
  status=${PIPESTATUS[1]}
  case "$status" in 0 | 2) exit "$status" ;; esac
done
grep -Eq '"tool_name"[[:space:]]*:[[:space:]]*"(Read|AskUserQuestion)"' <<<"$input" && exit 0
echo "Stop. The pstack lock needs Python and found none that works. Install Python 3 from python.org, then open the session again." >&2
exit 2
