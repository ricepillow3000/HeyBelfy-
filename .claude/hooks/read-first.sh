#!/bin/sh
for py in python3 python "py -3"; do
  if $py -c "import json" >/dev/null 2>&1; then exec $py "$(dirname "$0")/read-first.py"; fi
done
echo "No Python found, so the read-first lock can't run. Install Python, then start a new session." >&2
exit 0
