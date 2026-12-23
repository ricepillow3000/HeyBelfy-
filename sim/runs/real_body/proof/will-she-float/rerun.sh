#!/bin/bash
cd "$(dirname "$0")/../.." || exit 1
PY=${PY:-../../.venv/Scripts/python.exe}
echo '$ python proof/will-she-float/balloon_check.py'
$PY proof/will-she-float/balloon_check.py < /dev/null
echo; echo '$ python will_she_float.py'
$PY will_she_float.py < /dev/null
echo; echo '$ python -m pytest -q test_body.py test_will_she_float.py test_pretend_pico.py -k "heavier_than or body or float or one_entry or without_balloons"'
$PY -m pytest -q -p no:cacheprovider test_body.py test_will_she_float.py test_pretend_pico.py -k "heavier_than or body or float or one_entry or without_balloons" < /dev/null 2>&1 | tail -n 2
