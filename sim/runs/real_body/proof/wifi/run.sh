set -u
PY=${PY:-../../.venv/Scripts/python.exe}
OUT=proof/wifi
cd "$(dirname "$0")/../.."
echo "commit: $(git rev-parse HEAD)" > "$OUT/run_times.txt"
echo "started: $(date -Iseconds)" >> "$OUT/run_times.txt"
$PY wifi_drop.py --body "$OUT/body_36in.json" --out "$OUT" --seeds 0 20 < /dev/null > "$OUT/results.txt" 2>&1
echo "wifi_drop exit: $?" >> "$OUT/results.txt"
echo "flights done: $(date -Iseconds)" >> "$OUT/run_times.txt"
$PY compare.py "$OUT/fine.jsonl" "$OUT/silent10.jsonl" --png "$OUT/compare.png" < /dev/null > "$OUT/compare.txt" 2>&1
echo "compare exit: $?" >> "$OUT/compare.txt"
echo "finished: $(date -Iseconds)" >> "$OUT/run_times.txt"
cat "$OUT/run_times.txt" "$OUT/results.txt"
