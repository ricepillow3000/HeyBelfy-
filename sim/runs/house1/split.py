import json, os, sys, time, zipfile
from collections import deque
import numpy as np
sys.path.insert(0, "C:/Users/john4/Claude/Projects/HeyBelfy/sim/python")
import belfy_env as E, gate, homes
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mapper
from stable_baselines3 import PPO
from sb3_contrib import RecurrentPPO

GAPS = tuple(float(g) for g in os.environ.get("GAPS", "").split(",") if g)
TOL = float(os.environ.get("TOL", "0.5"))
GOVERN = os.environ.get("GOVERN") == "1"
OWN_MAP = os.environ.get("PLANNER") == "map"


class SafeEnv(E.BlankRoomEnv):
    def _cap(self, vel):
        vel = E.BlankRoomEnv._cap(vel)
        if not GOVERN:
            return vel
        limit = np.interp(self._clearance(), [0.05, E.ZONE_GAP], [E.GENTLE_SPEED, E.MAX_SPEED])
        speed = np.linalg.norm(vel)
        return vel * (limit / speed) if speed > limit else vel


class Planner:
    def __init__(self, goal, boxes, room):
        d, rep = E.path_distance_map(goal, boxes, room)
        ok = np.isfinite(d)
        order = np.argsort(d[ok])
        self.spots = np.vstack([goal, rep[ok][order]])
        self.left = np.concatenate([[0.0], d[ok][order]])
        self.fats = [np.hstack([boxes[:, :2] - E.RADIUS - g, boxes[:, 2:] + E.RADIUS + g]) for g in (0.0, *GAPS)]
        self.stop, self.age = goal, 99

    def next_stop(self, pos):
        self.age += 1
        if self.age < 5:
            return self.stop
        d = self.spots - pos
        d = np.where(np.abs(d) < 1e-9, 1e-9, d)[:, None, :]
        best = []
        for fat in self.fats:
            t1, t2 = (fat[None, :, :2] - pos) / d, (fat[None, :, 2:] - pos) / d
            near, far = np.minimum(t1, t2).max(axis=2), np.maximum(t1, t2).min(axis=2)
            free = np.flatnonzero(~((near < far) & (far > 0) & (near < 1)).any(axis=1))
            best.append(free[0] if len(free) else None)
        pick = best[0] if best[0] is not None else 0
        for i in best[1:]:
            if i is not None and self.left[i] <= self.left[pick] + TOL:
                pick = i
                break
        self.stop, self.age = self.spots[pick], 0
        return self.stop


def load(path):
    with zipfile.ZipFile(path) as z:
        recurrent = "recurrent" in json.loads(z.read("data"))["policy_class"]["__module__"]
    return (RecurrentPPO if recurrent else PPO).load(path, device="cpu")


def fly(model, home):
    env = SafeEnv(n_boxes=0, held_out=True, senses="v2")
    env.reset(seed=home["seed"])
    env.room, env.boxes = np.array(home["size"], dtype=float), homes.boxes(home)
    env.pos, env.goal = np.array(home["start"], dtype=float), np.array(home["nest"], dtype=float)
    env.vel, env.steps = np.zeros(2), 0
    env.max_steps *= int(os.environ.get("TIME", "1"))
    env.nest_seen_at, env.nest_since = None, 0.0
    env._remember_nest()
    plan = mapper.FeelerMap(env.room, float(os.environ.get("LEAD", "0"))) if OWN_MAP else Planner(env.goal, env.boxes, env.room)

    def look():
        real = env.goal, env.nest_seen_at, env.nest_since
        if OWN_MAP:
            plan.see(env.pos, env.heading, env._feelers() * E.FEELER_RANGE)
            nest = env.goal if not E._blocked(env.pos, env.goal, env.boxes) else env.nest_seen_at
            env.goal = plan.next_stop(env.pos, nest)
        else:
            env.goal = plan.next_stop(env.pos)
        obs = env._obs()
        env.goal, env.nest_seen_at, env.nest_since = real
        return obs

    stack = gate.stack_of(model, "v2")
    first = look()
    looks = deque([np.zeros_like(first)] * (stack - 1) + [first], maxlen=stack)
    bumps, hits, steps, memory = 0, [], 0, None
    while True:
        speed = float(np.linalg.norm(env.vel))
        action, memory = model.predict(np.concatenate(list(looks)), state=memory, episode_start=np.array([steps == 0]), deterministic=True)
        _, _, landed, truncated, info = env.step(action)
        looks.append(look())
        steps += 1
        bumps += info["wall_hit"]
        if env.bump:
            hits.append(speed)
        if landed or truncated:
            return {"landed": bool(landed), "bumps": int(bumps), "steps": steps, "hits": hits}


if __name__ == "__main__":
    m = load(sys.argv[1])
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 200
    for level in map(int, os.environ.get("LEVELS", "0,7,8,9").split(",")):
        t = time.time()
        logs = [fly(m, homes.make_home(s, level)) for s in list(homes.VALID)[:n]]
        print(f"level {level}: landed {sum(l['landed'] for l in logs)}/{len(logs)}, mean bumps {np.mean([l['bumps'] for l in logs]):.2f}, "
              f"mean steps {np.mean([l['steps'] for l in logs]):.1f}, hard hits/trip {np.mean([sum(h > E.GENTLE_SPEED for h in l['hits']) for l in logs]):.2f}, "
              f"fastest hit {max([max(l['hits'], default=0) for l in logs]):.3f} m/s  ({time.time() - t:.0f}s)", flush=True)
