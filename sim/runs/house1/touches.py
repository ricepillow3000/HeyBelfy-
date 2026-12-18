import os, sys
from collections import Counter
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import split
from split import E, homes
from lidar import lidar
from stable_baselines3 import PPO

TRUTH_RAYS = 720


def ahead(points, pos, vel):
    speed = np.linalg.norm(vel)
    if speed < 1e-9:
        return np.inf
    u = vel / speed
    r = points - pos
    along, side = r @ u, np.abs(r @ [-u[1], u[0]])
    block = (along > -E.RADIUS) & (side < E.RADIUS - 0.005)
    return (along[block] - np.sqrt(E.RADIUS ** 2 - side[block] ** 2)).min(initial=np.inf)


def truth_points(pos, heading, room, boxes):
    angles = heading + np.arange(TRUTH_RAYS) * 2 * np.pi / TRUTH_RAYS
    reach = lidar(pos, heading, room, boxes, TRUTH_RAYS, 6.0) * 6.0
    return pos + reach[:, None] * np.stack([np.cos(angles), np.sin(angles)], 1)


def names(home):
    solid = [p["type"] for p, s in zip(home["furniture"], homes.solid(home)) if s]
    return ["room edge"] * 4 + ["wall"] * len(home["walls"]) + solid


def probe(model, home, rows):
    label = names(home)
    seen = {}
    real_cap, real_step = split.SafeEnv._cap, split.SafeEnv.step

    def cap(self, vel):
        out = real_cap(self, vel)
        seen.update(raw=E.BlankRoomEnv._cap(vel), moving=out.copy(), pos=self.pos.copy(), heading=self.heading, felt=self.felt)
        return out

    def step(self, action):
        before = set(self.in_contact)
        prev = float(np.linalg.norm(self.vel))
        out = real_step(self, action)
        contacts = self._contacts(self.pos)
        new = contacts.keys() - before
        if new:
            m, p = seen["moving"], seen["pos"]
            k, impact = max(((k, -(m @ contacts[k])) for k in new), key=lambda t: t[1])
            sp = np.linalg.norm(m)
            side = np.degrees(abs(np.angle(np.exp(1j * (np.arctan2(m[1], m[0]) - seen["heading"]))))) if sp > 1e-9 else 0.0
            rows.append(dict(seed=home["seed"], prev=prev, moving=float(sp), impact=float(impact), bump=bool(self.bump), what=label[k],
                             felt=float(ahead(seen["felt"], p, seen["raw"])) if len(seen["felt"]) else np.inf,
                             truth=float(ahead(truth_points(p, seen["heading"], self.room, self.boxes), p, seen["raw"])),
                             motion_vs_heading=float(side)))
        return out

    split.SafeEnv._cap, split.SafeEnv.step = cap, step
    try:
        return split.fly(model, home)
    finally:
        split.SafeEnv._cap, split.SafeEnv.step = real_cap, real_step


def hist(values, edges):
    counts = np.histogram(values, edges)[0]
    return "  ".join(f"[{a:.2f},{b:.2f}): {c}" for a, b, c in zip(edges[:-1], edges[1:], counts))


if __name__ == "__main__":
    model = PPO.load(sys.argv[1], device="cpu")
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 20
    level = int(os.environ.get("LEVELS", "9"))
    rows, logs = [], []
    for s in list(homes.VALID)[:n]:
        logs.append(probe(model, homes.make_home(s, level), rows))
    bumps = [r for r in rows if r["bump"]]
    print(f"houses {n} level {level} GOVERN={split.SafeEnv.govern}: landed {sum(l['landed'] for l in logs)}/{n}, "
          f"mean bumps {np.mean([l['bumps'] for l in logs]):.2f}, hard hits/trip {np.mean([sum(h > E.GENTLE_SPEED for h in l['hits']) for l in logs]):.2f}, "
          f"fastest hit {max([max(l['hits'], default=0) for l in logs]):.3f}, new touches {len(rows)}, of them bumps {len(bumps)}", flush=True)
    speeds = [0, 0.03, 0.05, 0.08, 0.11, 0.12, 0.15, 0.2, 0.25, 0.301]
    print("all touches, speed in the touch step:", hist([r["moving"] for r in rows], speeds))
    print("bump speed before step (fly's number):", hist([r["prev"] for r in bumps], speeds))
    print("bump speed in the step it touched:   ", hist([r["moving"] for r in bumps], speeds))
    print("bump impact into the surface:        ", hist([r["impact"] for r in bumps], speeds))
    print("what she bumped:", dict(Counter(r["what"] for r in bumps)))
    print("motion vs heading at bump (deg):", hist([r["motion_vs_heading"] for r in bumps], [0, 30, 60, 90, 135, 180.1]))
    gaps = [-1, -0.05, 0, 0.05, 0.1, 0.2, 0.3, 1, 9.1]
    print("felt room ahead at bump (m):", hist(np.minimum([r["felt"] for r in bumps], 9), gaps))
    print("true room ahead at bump (m):", hist(np.minimum([r["truth"] for r in bumps], 9), gaps))
    for r in sorted(bumps, key=lambda r: -r["prev"])[:8]:
        print("fastest:", {k: (round(v, 3) if isinstance(v, float) else v) for k, v in r.items()})
