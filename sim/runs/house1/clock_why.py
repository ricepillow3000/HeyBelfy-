import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import split
from split import E, homes, mapper
from stable_baselines3 import PPO

CRUISE = E.MAX_SPEED * E.DT
SPOT = 0.5
AGO = 300
JUMP = 1.0
SLOW = 0.1


def inside(p, r, grow=0.0):
    return r[0] - grow <= p[0] <= r[2] + grow and r[1] - grow <= p[1] <= r[3] + grow


def walk_left(dmap, pos):
    d, rep = dmap
    i, j = np.clip(np.rint(np.asarray(pos) / E._STEP).astype(int), 0, np.array(d.shape) - 1)
    d, rep = d[max(i - 2, 0):i + 3, max(j - 2, 0):j + 3], rep[max(i - 2, 0):i + 3, max(j - 2, 0):j + 3]
    ok = np.isfinite(d)
    return float((d[ok] + np.hypot(*(rep[ok] - pos).T)).min(initial=np.inf))


def place(home, p):
    rooms, doors = home["rooms"], home["doors"]
    if any(inside(p, r, E.RADIUS) for r in doors):
        return "door"
    for k, r in enumerate(rooms):
        if inside(p, r):
            return k
    return "door"


def trace(model, home):
    seen = {"pos": [], "speed": [], "hit": [], "eye": [], "stop": []}
    real_step, real_look, real_stop = split.SafeEnv.step, split.NestEye.look, mapper.FeelerMap.next_stop

    def step(self, action):
        out = real_step(self, action)
        seen["pos"].append(self.pos.copy())
        seen["speed"].append(float(np.linalg.norm(self.vel)))
        seen["hit"].append(bool(out[4]["wall_hit"]))
        return out

    def look(self, pos, nest, boxes):
        real_look(self, pos, nest, boxes)
        seen["eye"].append(self.seen_at is not None)

    def next_stop(self, pos, nest):
        out = real_stop(self, pos, nest)
        seen["stop"].append(np.array(out, float))
        return out

    split.SafeEnv.step, split.NestEye.look, mapper.FeelerMap.next_stop = step, look, next_stop
    try:
        log = split.fly(model, home)
    finally:
        split.SafeEnv.step, split.NestEye.look, mapper.FeelerMap.next_stop = real_step, real_look, real_stop
    return log, {k: np.array(v) for k, v in seen.items()}


def explain(home, log, seen):
    nest, start, boxes, room = np.array(home["nest"]), np.array(home["start"]), homes.boxes(home), np.array(home["size"])
    dmap = E.path_distance_map(nest, boxes, room)
    path = walk_left(dmap, start)
    n = log["steps"]
    pos = seen["pos"]
    where = [place(home, p) for p in pos]
    start_room = place(home, start)
    kind = ["door" if w == "door" else "bed" if w == 0 else "hall" if w == 1 else "start" if w == start_room else "side" for w in where]
    eye = seen["eye"][1:]
    first = int(np.argmax(eye)) + 1 if eye.any() else None
    side_rooms = {w for w, k in zip(where, kind) if k == "side"}
    side_before = {w for w, k, s in zip(where, kind, eye) if k == "side" and not s}
    spot = [tuple(c) for c in np.floor(pos / SPOT).astype(int)]
    first_at, again = {}, 0
    for t, c in enumerate(spot):
        first_at.setdefault(c, t)
        again += t - first_at[c] > AGO
    stops = seen["stop"]
    jumps = int((np.linalg.norm(np.diff(stops, axis=0), axis=1) > JUMP).sum())
    left = [walk_left(dmap, pos[min(int(f * n), n) - 1]) if f else path for f in (0, 0.25, 0.5, 0.75, 1.0)]
    share = {k: kind.count(k) / n for k in ("start", "hall", "door", "side", "bed")}
    return {"seed": home["seed"], "end": split.why(log), "steps": n, "clock": log["clock"], "path": path, "cruise": path / CRUISE,
            "first_seen": first, "left": left, "side_rooms": len(side_rooms), "side_before_seen": len(side_before),
            "rooms": len(home["rooms"]) - 1, "share": share, "again": again / n, "jumps": jumps,
            "slow": float(np.mean(seen["speed"] < SLOW)), "touching": float(np.mean(seen["hit"]))}


def row(r):
    s = r["share"]
    return (f"seed={r['seed']} end={r['end']} steps={r['steps']}/{r['clock']} walk={r['path']:.1f}m cruise={r['cruise']:.0f} "
            f"clock/cruise={r['clock'] / r['cruise']:.2f} first_seen={r['first_seen']} "
            f"walk_left@0/25/50/75/100%={'/'.join(f'{v:.1f}' for v in r['left'])}m "
            f"side_rooms={r['side_rooms']}/{r['rooms'] - 2} before_seen={r['side_before_seen']} "
            f"time start/hall/door/side/bed={s['start']:.2f}/{s['hall']:.2f}/{s['door']:.2f}/{s['side']:.2f}/{s['bed']:.2f} "
            f"revisit={r['again']:.2f} stop_jumps={r['jumps']} slow={r['slow']:.2f} touching={r['touching']:.2f}")


if __name__ == "__main__":
    model = PPO.load(sys.argv[1], device="cpu")
    seeds = [int(s) for s in sys.argv[2].split(",")]
    level = int(os.environ.get("LEVELS", "10"))
    rows = []
    for s in seeds:
        home = homes.make_home(s, level)
        rows.append(explain(home, *trace(model, home)))
        print(row(rows[-1]), flush=True)
    mean = lambda f: np.mean([f(r) for r in rows])
    ends = [r["end"] for r in rows]
    print("ends: " + ", ".join(f"{k} {ends.count(k)}" for k in ("landed", "hard hit", "stuck", "clock")), flush=True)
    print(f"mean over {len(rows)}: clock/cruise {mean(lambda r: r['clock'] / r['cruise']):.2f}, never saw nest {sum(r['first_seen'] is None for r in rows)}, "
          f"side rooms entered {mean(lambda r: r['side_rooms']):.1f} of {mean(lambda r: r['rooms'] - 2):.1f}, "
          f"time start/hall/door/side/bed " + "/".join(f"{mean(lambda r: r['share'][k]):.2f}" for k in ("start", "hall", "door", "side", "bed")) +
          f", revisit {mean(lambda r: r['again']):.2f}, stop jumps {mean(lambda r: r['jumps']):.0f}, slow {mean(lambda r: r['slow']):.2f}, "
          f"touching {mean(lambda r: r['touching']):.2f}", flush=True)
