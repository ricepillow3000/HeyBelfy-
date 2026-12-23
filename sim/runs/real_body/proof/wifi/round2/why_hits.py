import pathlib
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parents[3]
sys.path[:0] = [str(HERE)]
import numpy as np

import pretend_pico
import wasm_pico
import wifi_drop


class Watched(pretend_pico.World):
    def fly(self, ms, power):
        before = self.hits
        super().fly(ms, power)
        if self.hits > before:
            print(f"  hard hit at {self.env.clock:.1f} s, flap power {tuple(float(p) for p in power)}, speed after {np.linalg.norm(self.env.vel):.3f} m/s", flush=True)


wifi_drop.pretend_pico.World = Watched
with tempfile.TemporaryDirectory() as folder:
    wasm = wasm_pico.build(folder)
    for trouble, seed in (("silent 3 s", 5), ("silent 10 s", 5), ("silent 10 s", 8)):
        print(f"one sensor, wander then stop, {trouble}, seed {seed}", flush=True)
        row, _, log = wifi_drop.flight(wasm, HERE / "proof/wifi/body_36in.json", "one sensor", "wander then stop", trouble, seed)
        landed = next(r["t"] for r in log if r["query"].get("go") == "stop" and r["status_code"] == 200)
        print(f"  trouble starts {row['start_s']} s, first stop that reached her was sent at {landed} s, hits {row['hits']}", flush=True)
