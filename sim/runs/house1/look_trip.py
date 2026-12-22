import os, sys
os.environ.update(GOVERN="1", PLANNER="map")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import split, mapper, homes, belfy_env as E
from stable_baselines3 import PPO
from collections import deque

m = PPO.load("../../models/house_safe_seed0.zip", device="cpu")
home = homes.make_home(list(homes.VALID)[int(sys.argv[1])], 9)
env = split.SafeEnv(n_boxes=0, held_out=True, senses="v2")
env.reset(seed=home["seed"])
env.room, env.boxes = np.array(home["size"], float), homes.boxes(home)
env.pos, env.goal = np.array(home["start"], float), np.array(home["nest"], float)
env.vel, env.steps = np.zeros(2), 0
env.nest_seen_at, env.nest_since = None, 0.0
env._remember_nest()
fm = mapper.FeelerMap(env.room)
path, stops, seen_step, heads, hits_log, last_hit = [], [], None, [], [], False
def look():
    global seen_step
    real = env.goal, env.nest_seen_at, env.nest_since
    fm.see(env.pos, env.heading, env._feelers() * E.FEELER_RANGE)
    nest = env.goal if not E._blocked(env.pos, env.goal, env.boxes) else env.nest_seen_at
    if nest is not None and seen_step is None:
        seen_step = len(path)
    env.goal = fm.next_stop(env.pos, nest)
    stops.append(env.goal.copy())
    o = env._obs()
    env.goal, env.nest_seen_at, env.nest_since = real
    return o
first = look()
looks = deque([np.zeros_like(first)] * 3 + [first], maxlen=4)
while True:
    path.append(env.pos.copy())
    heads.append(float(env.heading))
    hits_log.append(False if not path[:-1] else last_hit)
    _, _, landed, trunc, info = env.step(m.predict(np.concatenate(list(looks)), deterministic=True)[0])
    looks.append(look())
    last_hit = bool(info["wall_hit"])
    if landed or trunc:
        break
path, stops = np.array(path), np.array(stops)
fig, ax = plt.subplots(figsize=(8, 8))
g = fm.grid.T.astype(float)
ax.imshow(np.where(g == 0, np.nan, g), origin="lower", extent=[0, env.room[0], 0, env.room[1]], cmap="Pastel1", alpha=.6)
for b in env.boxes:
    ax.add_patch(plt.Rectangle(b[:2], *(b[2:] - b[:2]), fill=False, ec="k", lw=1))
ax.plot(*path.T, "b-", lw=1)
ax.plot(*stops[::5].T, "r.", ms=3)
ax.plot(*home["start"], "go", ms=10); ax.plot(*home["nest"], "r*", ms=16)
ax.set_title(f"home {home['seed']} L9: landed={landed}, steps={len(path)}, nest seen at step {seen_step}")
fig.savefig(f"trip_{sys.argv[1]}.png", dpi=80)
print(landed, len(path), seen_step)
for k in range(0, len(path), 60): print(k, np.round(path[k], 2), np.round(stops[k], 2), round(float(np.linalg.norm(stops[k] - path[k])), 2))
import json
json.dump({"seed": home["seed"], "level": 9, "landed": bool(landed), "room": [float(v) for v in env.room], "boxes": [[float(v) for v in b] for b in env.boxes], "nest": [float(v) for v in home["nest"]], "path": [[float(p[0]), float(p[1]), h] for p, h in zip(path, heads)]}, open(f"trip_{sys.argv[1]}.json", "w"))
json.dump({"seed": home["seed"], "level": 9, "dt": E.DT, "size": [float(v) for v in home["size"]], "steps": [[float(p[0]), float(p[1]), h, b] for p, h, b in zip(path, heads, hits_log)], "landed": bool(landed), "bumps": int(sum(hits_log))}, open(f"trip_{sys.argv[1]}_film.json", "w"))
