set -u
PY=${PY:-../../.venv/Scripts/python.exe}
OUT=proof/wifi/round3
cd "$(dirname "$0")/../../.."
echo "commit: $(git rev-parse HEAD)" > "$OUT/run_times.txt"
echo "started: $(date -Iseconds)" >> "$OUT/run_times.txt"
$PY wifi_drop.py --body proof/wifi/body_36in.json --out "$OUT" --seeds 0 20 --pilots "wander then stop" < /dev/null > "$OUT/results.txt" 2>&1
echo "wifi_drop exit: $?" >> "$OUT/results.txt"
$PY "$OUT/against_round2.py" < /dev/null > "$OUT/against_round2.txt" 2>&1
echo "finished: $(date -Iseconds)" >> "$OUT/run_times.txt"
cat "$OUT/run_times.txt" "$OUT/results.txt" "$OUT/against_round2.txt"
