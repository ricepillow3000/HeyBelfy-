"""Flies 5 pilots in the same 100 made-up homes and saves every look. The rule is in RULE.md. Run: python fly.py trips.npz"""
import ctypes
import os

ctypes.windll.kernel32.SetPriorityClass(ctypes.c_void_p(-1), 0x40)
os.environ["OPENBLAS_NUM_THREADS"] = "1"
import json
import pathlib
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "sim_to_real"))
import cross_house as X
import numpy as np

PILOTS = ("still", "random", "wall as it was", "wall", "forward")
X.PRACTICE = range(44_700, 44_800)
MINUTES = 10


def main(out):
    logs, homes, rows = {}, {}, []
    with tempfile.TemporaryDirectory() as folder:
        for k, seed in enumerate(X.PRACTICE):
            plan = X.practice(seed, 7 + k % 3)._replace(drawn=False)
            spots = set()
            for name in PILOTS:
                env = X.start(plan, seed, "today", folder)
                spots.add((X.judge.fingerprint(env), *map(float, env.pos), float(env.heading)))
                log = X.fly_brain(env, seed, name, "today", MINUTES, X.tuned(name, "today"))
                path = X.count(log[:, :2], plan, env.radius)
                row = {"home": seed, "pilot": name, "path": [[int(t), int(room), how] for t, room, how in path], "hard": int(log[:, 4].sum())}
                row["new"] = X.by({"path": " ".join(f"{t * X.TICK / 60:.2f}{how}{room}" for t, room, how in path), "hits": "", "stuck": "0" * MINUTES}, MINUTES).new
                rows.append(row)
                logs[f"{seed}|{name}"] = log
            if len(spots) != 1:
                raise SystemExit(f"home {seed}: the 5 pilots didn't start the same")
            h = plan.house
            homes[seed] = {"level": 7 + k % 3, "size": list(map(float, h["size"])), "rooms": plan.rooms, "doors": plan.doors, "boxes": h["boxes"], "radius": float(env.radius),
                           "furniture": h["furniture"]}
            print(seed, [r["new"] for r in rows[-5:]], [r["hard"] for r in rows[-5:]], flush=True)
    kept = {"code": "cross_house.py at 5a2a7d6", "tick_s": X.TICK, "minutes": MINUTES, "pilots": PILOTS, "homes": homes, "rows": rows}
    half = pathlib.Path(out).with_suffix(".part")
    with half.open("wb") as f:
        np.savez_compressed(f, about=np.array(json.dumps(kept, default=lambda v: v.tolist())), **logs)
    half.replace(out)


main(sys.argv[1])
