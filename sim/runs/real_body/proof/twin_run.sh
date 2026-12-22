set -u
PY=${PY:-../../.venv/Scripts/python.exe}
cd "$(dirname "$0")/.."
mkdir -p proof
up() { for i in $(seq 1 600); do curl -s -o /dev/null "http://127.0.0.1:$1/status" && return 0; sleep 0.1; done; echo "port $1 never came up"; exit 1; }
$PY pretend_pico.py --port 18080 --wav proof/chirp.wav --seconds 30 < /dev/null > proof/pretend_pico.out 2>&1 &
PRETEND=$!
up 18080
$PY flight_log.py --to 127.0.0.1:18080 --listen 127.0.0.1:18081 --log proof/pretend.jsonl < /dev/null > proof/flight_log_pretend.out 2>&1 &
LOG1=$!
up 18081
$PY twin_flight.py --ip 127.0.0.1:18081 < /dev/null
kill $LOG1
wait $PRETEND
$PY wasm_pico.py --port 18090 --seconds 40 < /dev/null > proof/wasm_pico.out 2>&1 &
REAL=$!
up 18090
$PY flight_log.py --to 127.0.0.1:18090 --listen 127.0.0.1:18091 --log proof/firmware.jsonl < /dev/null > proof/flight_log_firmware.out 2>&1 &
LOG2=$!
up 18091
$PY twin_flight.py --ip 127.0.0.1:18091 < /dev/null
kill $LOG2
wait $REAL
$PY compare.py proof/pretend.jsonl proof/firmware.jsonl --png proof/compare.png < /dev/null > proof/compare.txt 2>&1
$PY chirp_fft.py proof/chirp.wav < /dev/null > proof/chirp_fft.txt 2>&1
echo "chirp_fft exit: $?" >> proof/chirp_fft.txt
