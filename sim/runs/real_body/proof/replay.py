import json, sys, tempfile
sys.path.insert(0, ".")
from compare import load, since_start
from wasm_pico import Firmware, build
recs = since_start(load("proof/pretend.jsonl")[0])
same, differ = 0, []
with tempfile.TemporaryDirectory() as folder:
    fw = Firmware(build(folder), (1,))
    for r in recs:
        if not r["status_code"]:
            continue
        fw.until(fw.woke + round(r["t"] * 1000))
        if r["path"] == "/cmd":
            fw.ask("/cmd", r["query"])
        else:
            mine, real = json.loads(r["body"])["mode"], json.loads(fw.ask("/status", {})["body"])["mode"]
            same += mine == real
            if mine != real:
                differ.append((round(r["t"], 3), mine, real))
    fw.close()
print(f"pretend flight's own command times replayed into her real code: same mode on {same} of {same + len(differ)} polls")
print("different:", differ)
