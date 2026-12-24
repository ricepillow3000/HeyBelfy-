"""Flies one saved trip again and also keeps every laser reading and move. Stops if the path isn't the same as the checked one."""
import json, pathlib, sys, tempfile
import numpy as np
S = pathlib.Path(__file__).resolve().parent.parent
src = S / "five_pilots_tree/sim/runs/sim_to_real/cross_house.py"
code = src.read_text(encoding="utf-8")
for a, b in (("np.zeros((len(slow) + 1, 5))", "np.zeros((len(slow) + 1, 7))"),
             ("log[t + 1] = now[0], now[1], now[4], now[8], float(hard)", "log[t + 1] = now[0], now[1], now[4], now[8], float(hard), front, float(last)")):
    assert code.count(a) == 1, a
    code = code.replace(a, b)
import types
X = types.ModuleType("rec"); X.__file__ = str(src); sys.modules["rec"] = X
sys.path.insert(0, str(src.parent))
exec(compile(code, str(src), "exec"), X.__dict__)
X.PRACTICE = range(44_700, 44_800)
with tempfile.TemporaryDirectory() as folder:
    plan = X.practice(44700, 7)._replace(drawn=False)
    env = X.start(plan, 44700, "today", folder)
    log = X.fly_brain(env, 44700, "wall", "today", 10, X.tuned("wall", "today"))
old = np.load(S / "five_pilots/trips.npz")
same = np.array_equal(old["44700|wall"], log[:, :5])
print("same path as the checked trip:", same, "| MAX_M", X.MAX_M, "| cone half", X.LEVEL)
if not same: raise SystemExit("not the same trip")
home = json.loads(old["about"].item())["homes"]["44700"]
np.savez_compressed(S / "simple_video/trip.npz", log=log, about=json.dumps({"home": home, "tick_s": X.TICK, "max_m": X.MAX_M, "half_deg": X.LEVEL, "seed": 44700, "pilot": "wall"}))
v = np.hypot(*np.diff(log[:, :2], axis=0).T) / X.TICK * 100
print("reading", log[1:, 5].min(), log[1:, 5].max(), "at max", (log[1:, 5] >= X.MAX_M - 1e-6).mean(), "speed cm/s", v.max(), "reflex", (log[:, 3] > 0).mean(), "moves", np.bincount(log[1:, 6].astype(int)))
