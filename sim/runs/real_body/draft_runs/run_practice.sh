#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
PY=${PY:-python}
"$PY" drafts.py practice draft_runs/body36.json < /dev/null | tee draft_runs/practice_body36.txt
"$PY" drafts.py practice 0.06 0.07 0.08 draft_runs/body36.json < /dev/null | tee draft_runs/practice_fine_body36.txt
"$PY" draft_runs/air_check.py draft_runs/body36.json < /dev/null | tee draft_runs/air_check_body36.txt
