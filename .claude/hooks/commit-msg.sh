#!/bin/sh
for py in python3 python "py -3"; do
  if $py -c "import secrets" >/dev/null 2>&1; then exec $py "$(dirname "$0")/coin-flip.py" "$1"; fi
done
echo "No Python found, so my coin flip can't run. Install Python, then commit again." >&2
exit 1
