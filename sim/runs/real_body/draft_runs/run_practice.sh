#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
PY=${PY:-python}
"$PY" draft_runs/make_body36.py < /dev/null
"$PY" drafts.py practice draft_runs/body36.json < /dev/null | tee draft_runs/practice_body36.txt
"$PY" drafts.py practice 0.06 0.07 0.08 draft_runs/body36.json < /dev/null | tee draft_runs/practice_fine_body36.txt
"$PY" draft_runs/air_check.py draft_runs/body36.json < /dev/null | tee draft_runs/air_check_body36.txt
"$PY" drafts.py patient 0.05 0.1 0.15 0.2 draft_runs/body36.json < /dev/null | tee draft_runs/patient_body36.txt
