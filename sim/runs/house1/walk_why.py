"""Where her time goes when people walk, practice houses only (10000 and up, never VALID).
Each step she gets closer to the nest along the true floor is moving; every other step is lost and gets one reason, first match wins:
a person within NEAR m of her edge (in a doorway or hallway, or in a room), the few steps after her map forgot its walls,
her own map sending her the long way because of walls that are not really there, her stop flipping back and forth, or other.
Run: PLANNER=map GOVERN=ahead LIDAR_RAYS=36 LIDAR_RANGE=6 WALKERS=4 LV=10 N=20 python walk_why.py BRAIN.zip"""
import copy, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import split, mapper, people
import belfy_env as E
from stable_baselines3 import PPO

NEAR, WIPED, FLIP, SLOW, DETOUR, REAL = 1.0, 30, 20, 0.01, 1.0, 0.1
PLACES, MODES = ("in a doorway or hall", "in a room"), ("held up by her", "pausing at a stop", "walking")
KINDS = ("moving", *(f"person {p}, {m}" for p in PLACES for m in MODES), "after a map wipe", "ghost wall detour", "replanning loop", "other")


class Watch:
    def __init__(self):
        self.real, self.halls, self.calls, self.gaps, self.where, self.mode, self.depth = None, [], [], [], [], [], 0


W = Watch()
_next_stop, _crowd_step = mapper.FeelerMap.next_stop, people.Crowd.step


def _ghosts(plan):
    ii, jj = np.nonzero(plan.grid == mapper.WALL)
    at = plan.origin + (np.stack([ii, jj], 1) + 0.5) * mapper.CELL
    gap = np.full(len(at), np.inf)
    for x0, y0, x1, y1 in W.real:
        gap = np.minimum(gap, np.hypot(np.maximum(np.maximum(x0 - at[:, 0], at[:, 0] - x1), 0), np.maximum(np.maximum(y0 - at[:, 1], at[:, 1] - y1), 0)))
    return ii[gap > REAL], jj[gap > REAL]


def _reach(plan, pos):
    return np.inf if plan.last[1] is None else plan.last[1][plan.cell(pos)]


def next_stop(self, pos, nest):
    if W.depth:
        return _next_stop(self, pos, nest)
    replan = not (self.age + 1 < 5 and self.stop is not None)
    walls = int((self.grid == mapper.WALL).sum())
    W.depth += 1
    stop = _next_stop(self, pos, nest)
    W.depth -= 1
    call = {"wipe": walls > 0 and not (self.grid == mapper.WALL).any(), "stop": np.array(stop, float) - pos, "detour": False}
    if replan and not call["wipe"]:
        gi, gj = _ghosts(self)
        if len(gi):
            clean = copy.copy(self)
            clean.grid, clean.score, clean.last, clean.age, clean.stop = self.grid.copy(), self.score.copy(), (None, None), 99, None
            clean.grid[gi, gj], clean.score[gi, gj] = mapper.OPEN, 0
            W.depth += 1
            _next_stop(clean, pos, nest)
            W.depth -= 1
            mine, theirs = _reach(self, pos), _reach(clean, pos)
            call["detour"] = bool(mine > theirs + DETOUR)
    W.calls.append(call)
    return stop


def crowd_step(self, her):
    _crowd_step(self, her)
    if len(self.rects):
        gap = [people._to_point(r, her) - E.RADIUS for r in self.rects]
        k = int(np.argmin(gap))
        W.gaps.append(gap[k])
        W.where.append(PLACES[0] if any(r[0] <= self.poses[k][0] <= r[2] and r[1] <= self.poses[k][1] <= r[3] for r in W.halls) else PLACES[1])
        W.mode.append(MODES[0] if self.blocked[k] else MODES[1] if self.state[k] is None or self.state[k][2] > 0 else MODES[2])
    else:
        W.gaps.append(np.inf)
        W.where.append(PLACES[1])
        W.mode.append(MODES[2])


mapper.FeelerMap.next_stop, people.Crowd.step = next_stop, crowd_step


def true_floor(home):
    w, h = home["size"]
    n = (round(w / mapper.CELL), round(h / mapper.CELL))
    at = (np.stack(np.meshgrid(np.arange(n[0]), np.arange(n[1]), indexing="ij"), -1) + 0.5) * mapper.CELL
    ok = (at[..., 0] > E.RADIUS) & (at[..., 0] < w - E.RADIUS) & (at[..., 1] > E.RADIUS) & (at[..., 1] < h - E.RADIUS)
    for x0, y0, x1, y1 in W.real:
        ok &= np.hypot(np.maximum(np.maximum(x0 - at[..., 0], at[..., 0] - x1), 0), np.maximum(np.maximum(y0 - at[..., 1], at[..., 1] - y1), 0)) >= E.RADIUS
    src = np.zeros(n, bool)
    src[tuple(np.clip((np.asarray(home["nest"]) / mapper.CELL).astype(int), 0, np.array(n) - 1))] = True
    d = mapper._settle(np.where(src, 0.0, np.inf), ok | src, mapper.MOVES, mapper.COSTS)
    return lambda p: d[tuple(np.clip((np.asarray(p) / mapper.CELL).astype(int), 0, np.array(n) - 1))]


def reasons(log, home):
    far = true_floor(home)
    path = [p[:2] for p in log["path"]]
    left = np.array([far(p) for p in path])
    wipes = [j for j, c in enumerate(W.calls) if c["wipe"]]
    out = []
    for k in range(1, len(path)):
        if np.isfinite(left[k - 1]) and left[k - 1] - left[k] >= SLOW:
            out.append("moving")
            continue
        j = k - 1
        flips = [a for a in range(max(j - FLIP, 1), min(j + 1, len(W.calls))) if W.calls[a]["stop"] @ W.calls[a - 1]["stop"] < 0]
        if W.gaps[j] < NEAR:
            out.append(f"person {W.where[j]}, {W.mode[j]}")
        elif any(0 <= j - w < WIPED for w in wipes):
            out.append("after a map wipe")
        elif any(W.calls[a]["detour"] for a in range(max(j - 4, 0), min(j + 1, len(W.calls)))):
            out.append("ghost wall detour")
        elif flips:
            out.append("replanning loop")
        else:
            out.append("other")
    return out, len(wipes)


if __name__ == "__main__":
    model = PPO.load(sys.argv[1], device="cpu")
    lv, n, first = int(os.environ.get("LV", "10")), int(os.environ.get("N", "20")), int(os.environ.get("FIRST", "10000"))
    if first < 10000:
        raise SystemExit("practice houses only: FIRST must be 10000 or more")
    total, trips = dict.fromkeys(KINDS, 0), []
    for seed in range(first, first + n):
        home = split.house(seed, lv)
        crowd = len(home.get("people", []))
        W.__init__()
        W.real = split.homes.boxes(home)[:len(split.homes.boxes(home)) - crowd]
        W.halls = home["doors"] + [r for r in home["rooms"] if min(r[2] - r[0], r[3] - r[1]) < people.WIDE]
        log = split.fly(model, home)
        why, wipes = reasons(log, home)
        counts = {k: why.count(k) for k in KINDS}
        for k in KINDS:
            total[k] += counts[k]
        trips.append(log["landed"])
        print(split.trip_line(seed, log) + f" wipes={wipes} " + " ".join(f"{k.replace(' ', '_')}={v}" for k, v in counts.items()), flush=True)
    lost = sum(v for k, v in total.items() if k != "moving")
    print(f"level {lv} houses {first}-{first + n - 1}: landed {sum(trips)}/{n}, steps {sum(total.values())}, moving {total['moving']}, lost {lost}", flush=True)
    for k in KINDS[1:]:
        print(f"  {k}: {total[k]} steps ({100 * total[k] / max(lost, 1):.0f}% of lost)", flush=True)
