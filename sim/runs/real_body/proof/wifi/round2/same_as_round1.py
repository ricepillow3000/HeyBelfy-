import json, pathlib, sys, tempfile
HERE = pathlib.Path(__file__).resolve().parents[3]
sys.path[:0] = [str(HERE)]
import wasm_pico
from wifi_drop import flight
old = {(r["sensors"], r["pilot"], r["trouble"], r["seed"]): r for r in map(json.loads, (HERE / "proof/wifi/flights.jsonl").read_text().splitlines())}
with tempfile.TemporaryDirectory() as d:
    wasm = wasm_pico.build(d)
    for trouble, name in (("none", "fine.jsonl"), ("silent 10 s", "silent10.jsonl")):
        row, _, log = flight(wasm, HERE / "proof/wifi/body_36in.json", "one sensor", "held forward", trouble, 0)
        was = {k: v for k, v in old["one sensor", "held forward", trouble, 0].items() if k != "ok"}
        same_log = "".join(json.dumps(r) + "\n" for r in log) == (HERE / "proof/wifi" / name).read_text()
        print(trouble, "same row:", row == was, "same log:", same_log, flush=True)
