set -u
PY=${PY:-../../.venv/Scripts/python.exe}
OUT=${OUT:-proof/round2}
cd "$(dirname "$0")/.."
mkdir -p "$OUT"
up() { for i in $(seq 1 600); do (exec 3<>"/dev/tcp/127.0.0.1/$1") 2>/dev/null && return 0; sleep 0.1; done; echo "port $1 never came up"; exit 1; }
$PY pretend_pico.py --port 18080 --room --wav "$OUT/chirp.wav" --seconds 40 < /dev/null > "$OUT/pretend_pico.out" 2>&1 &
PRETEND=$!
up 18080
$PY flight_log.py --to 127.0.0.1:18080 --listen 127.0.0.1:18081 --log "$OUT/pretend.jsonl" < /dev/null > "$OUT/flight_log_pretend.out" 2>&1 &
LOG1=$!
up 18081
$PY twin_flight.py --ip 127.0.0.1:18081 < /dev/null
kill $LOG1
wait $PRETEND
$PY wasm_pico.py --port 18090 --room --seconds 50 < /dev/null > "$OUT/wasm_pico.out" 2>&1 &
REAL=$!
up 18090
$PY flight_log.py --to 127.0.0.1:18090 --listen 127.0.0.1:18091 --log "$OUT/firmware.jsonl" < /dev/null > "$OUT/flight_log_firmware.out" 2>&1 &
LOG2=$!
up 18091
$PY twin_flight.py --ip 127.0.0.1:18091 < /dev/null
kill $LOG2
wait $REAL
$PY compare.py "$OUT/pretend.jsonl" "$OUT/firmware.jsonl" --png "$OUT/compare.png" < /dev/null > "$OUT/compare.txt" 2>&1
$PY chirp_fft.py "$OUT/chirp.wav" < /dev/null > "$OUT/chirp_fft.txt" 2>&1
echo "chirp_fft exit: $?" >> "$OUT/chirp_fft.txt"
cat "$OUT/compare.txt" "$OUT/chirp_fft.txt"
