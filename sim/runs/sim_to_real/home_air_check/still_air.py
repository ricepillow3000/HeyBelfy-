"""The flights behind the tables in HOMES.md: a Belfy who never moves, one who always goes forward, and the simple pilot, in the straight wind and in home_air.py.
Run plug_air.py on a copy first, then: python still_air.py COPY FIRST_HOME HOW_MANY SECONDS   (46300 200 600 for the tables)"""
import sys, time
R = sys.argv[1]; first, n, secs = int(sys.argv[2]), int(sys.argv[3]), float(sys.argv[4])
sys.path[:0] = [R + "/sim/runs/real_body", R + "/sim/python"]
import numpy as np
from numba import njit
import fast as F, belfy_env as E, home_air as A
from real_body import pool
from pilot import Pilot
@njit
def go(move, rng, now, room, boxes, cells, unseen, drawn, draft, obs, knobs, weak, path):
    hard = 0
    for i in range(len(path)):
        hard += F.step(rng, move, now, room, boxes, cells, unseen, drawn, draft, obs, knobs, weak, True)[1]
        path[i] = now[:2]
    return hard
def fly(h, air, real, move):
    env = F.FastEnv(homes=[h], air=air, like_chip=True, real_air=real); env.reset(seed=h["seed"])
    path = np.zeros((round(secs / .3), 2))
    if move is None:
        who, obs, hard = Pilot(seed=[11, h["seed"]]), env.obs.copy(), 0
        for i in range(len(path)):
            obs, _, _, _, info = env.step(who.pick(obs)); hard += info["hard"]; path[i] = env.pos
    else: hard = go(move, env.np_random, env.now, env.room, env.boxes, env._floor, env._unseen, np.array((*env.physics, *env.trouble, *env.chip), float), env.air_now, env.obs, env.knobs, env.weak, path)
    rooms, r = np.array(h["rooms"]), env.radius - 1e-6
    inside = (path[:, None] >= rooms[:, :2] + r).all(2) & (path[:, None] <= rooms[:, 2:] - r).all(2)
    held = np.mean([min(p.min() - r, (env.room - r - p).min(), E._gaps(env.boxes, p).min() - r) < .005 for p in path[::20]])
    return max(inside.any(0).sum() - 1, 0), hard, held, np.hypot(*np.diff(path, axis=0).T).sum()
def narrow(h, wide):
    out = []
    for x0, y0, x1, y1 in h["doors"]:
        x, y = ((x1 - x0 - wide) / 2, y1 - y0) if x1 - x0 > y1 - y0 else (x1 - x0, (y1 - y0 - wide) / 2)
        out += [[x0, y0, x0 + x, y0 + y], [x1 - x, y1 - y, x1, y1]]
    return {**{k: v for k, v in h.items() if k != "map"}, "boxes": [*h["boxes"], *out]}
homes = pool(range(first, first + n), [9])
teams = {.90: homes, .71: [narrow(h, .71) for h in homes]}
t = time.process_time()
def row(name, air, real, wide, move=E.IDLE, who="still"):
    rows, lost = [], 0
    for h in teams[wide]:
        try: rows.append(fly(h, air, real, move))
        except ValueError: lost += 1
    a = np.array(rows, float); m = a[:, 0]
    print(f"{who:8s} air {air:.2f} {name:12s} door {wide:.2f} homes {len(a)} new rooms {m.mean():.3f} +-{1.96*m.std(ddof=1)/len(m)**.5:.3f} | left her room {(m>0).mean():.1%} | hard hits {a[:,1].sum():.0f} | touching {a[:,2].mean():.0%} | drifted {a[:,3].mean():.1f} m | trips with a hard hit {(a[:,1]>0).mean():.1%} | cpu {time.process_time()-t:.0f}", flush=True)
MOVES = (E.IDLE, "still"), (E.FORWARD, "forward")
for turn, name in (((30, 60), "0.5-1 min"), ((60, 120), "1-2 min"), ((60, 300), "1-5 min"), ((120, 600), "2-10 min"), ((1e8, 1e9), "never turns")):
    A.TURN_S = turn
    for air in (.05, .10):
        for move, who in MOVES: row(name, air, True, .90, move, who)
A.TURN_S = 120, 600
for move, who in MOVES: row("straight", .10, False, .90, move, who)
for air in (.05, .10):
    row("straight", air, False, .71); row("home air", air, True, .71)
for turn, name in (((30, 60), "0.5-1 min"), ((1e8, 1e9), "never turns")):
    A.TURN_S = turn; row(name, .05, True, .90, None, "pilot")
