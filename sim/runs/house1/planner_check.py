import hashlib, json, os, sys, time
import numpy as np

for key, value in (("PLANNER", "map"), ("GOVERN", "ahead"), ("LIDAR_RAYS", "36"), ("LIDAR_RANGE", "6")):
    os.environ.setdefault(key, value)
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "python"))
if os.environ.get("HOMES_DIR"):
    sys.path.insert(0, os.environ["HOMES_DIR"])
import homes
import split, mapper
import belfy_env as E
from stable_baselines3 import PPO

TRACE = hashlib.sha1()
real_next_stop = mapper.FeelerMap.next_stop


def traced(self, pos, nest):
    stop = real_next_stop(self, pos, nest)
    TRACE.update(np.asarray(pos, float).tobytes() + np.asarray(stop, float).tobytes())
    return stop


mapper.FeelerMap.next_stop = traced


def trip(model, level, seed):
    global TRACE
    TRACE = hashlib.sha1()
    t = time.time()
    log = split.fly(model, homes.make_home(seed, level))
    return {"level": level, "seed": seed, "landed": log["landed"], "bumps": log["bumps"], "steps": log["steps"],
            "hard": sum(h > E.GENTLE_SPEED for h in log["hits"]), "hits": [round(h, 12) for h in log["hits"]],
            "plan": TRACE.hexdigest(), "secs": round(time.time() - t, 1)}


if __name__ == "__main__":
    out, ref = sys.argv[2], (sys.argv[3] if len(sys.argv) > 3 else None)
    old = {}
    if ref:
        with open(ref) as f:
            old = {(r["level"], r["seed"]): r for r in map(json.loads, f)}
    model = PPO.load(sys.argv[1], device="cpu")
    n = int(os.environ.get("N", "10"))
    same, total = 0, 0.0
    with open(out, "w") as f:
        for level in map(int, os.environ.get("LEVELS", "9").split(",")):
            for seed in list(homes.VALID)[:n]:
                r = trip(model, level, seed)
                f.write(json.dumps(r) + "\n")
                f.flush()
                total += r["secs"]
                line = f"L{level} seed {seed}: landed={r['landed']} steps={r['steps']} bumps={r['bumps']} hard={r['hard']} plan={r['plan'][:12]} {r['secs']}s"
                if ref:
                    o = old[(level, seed)]
                    match = all(o[k] == r[k] for k in ("landed", "bumps", "steps", "hard", "hits", "plan"))
                    same += match
                    line += f"  {'same' if match else 'DIFFERENT'} (was {o['secs']}s)"
                print(line, flush=True)
    print(f"total {total:.1f}s" + (f", {same} trips the same as {ref}" if ref else ""), flush=True)
