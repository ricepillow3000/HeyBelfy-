#!/bin/bash
HERE="$(cd "$(dirname "$0")" && pwd)"
FIRMWARE="$HERE/../../../../../hardware/prototype-1/firmware"
PY=${PY:-$HERE/../../../../.venv/Scripts/python.exe}
SCRATCH="$(mktemp -d)"
cp -r "$FIRMWARE/belfy_pico" "$FIRMWARE/tests" "$SCRATCH/"
cp "$HERE/one_bad_reading.py" "$SCRATCH/tests/test_one_bad_reading.py"
cd "$SCRATCH" || exit 1
for code in "the firmware as it is" "the firmware with two-in-a-row.patch"; do
  [ "$code" = "the firmware as it is" ] || git apply -p4 "$HERE/two-in-a-row.patch" || exit 1
  echo "== $code"
  "$PY" -m pytest -q -p no:cacheprovider --tb=no -rf tests < /dev/null
done
