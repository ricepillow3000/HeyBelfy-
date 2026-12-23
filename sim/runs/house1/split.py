import json, os, pathlib, sys, time
from collections import deque
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "python"))
import belfy_env as E, gate, homes, people
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mapper
from lidar import lidar
from stable_baselines3 import PPO

GAPS = tuple(float(g) for g in os.environ.get("GAPS", "").split(",") if g)
TOL = float(os.environ.get("TOL", "0.5"))
OWN_MAP = os.environ.get("PLANNER") == "map"
LIDAR_RAYS = int(os.environ.get("LIDAR_RAYS", "8"))
LIDAR_RANGE = float(os.environ.get("LIDAR_RANGE", "2.0"))
AHEAD, FLOOR, FELT = 0.3, 0.04, 400
PERSONAL = 0.1
NOISE = float(os.environ.get("LIDAR_NOISE", "0"))
DROP = float(os.environ.get("LIDAR_DROP", "0"))
RNG = np.random.default_rng(0)
PEOPLE = int(os.environ.get("PEOPLE", "0"))
WALKERS = int(os.environ.get("WALKERS", "0"))
TRIPS = os.environ.get("TRIPS", "")


def scan(env, n, reach, boxes=None):
    d = lidar(env.pos, env.heading, env.room, env.boxes if boxes is None else boxes, n, reach) * reach
    if NOISE or DROP:
        d = np.where(RNG.random(n) < DROP, reach, np.clip(d + RNG.normal(0, NOISE, n), 0, reach))
    return d


class SafeEnv(E.BlankRoomEnv):
    govern, felt, walkers = os.environ.get("GOVERN", ""), np.zeros((0, 2)), 0

    def _feelers(self):
        return scan(self, len(E.FEELER_ANGLES), E.FEELER_RANGE, self.boxes[:len(self.boxes) - self.walkers]) / E.FEELER_RANGE

    def _give_room(self, vel):
        d = np.where(people_rays(self, self.walkers), scan(self, LIDAR_RAYS, LIDAR_RANGE), np.inf)
        angle = self.heading + d.argmin() * 2 * np.pi / LIDAR_RAYS
        toward = np.array([np.cos(angle), np.sin(angle)])
        return vel - max(vel @ toward - (d.min() - E.RADIUS - PERSONAL), 0.0) * toward

    def _cap(self, vel):
        vel = E.BlankRoomEnv._cap(self._give_room(vel) if self.walkers else vel)
        if self.govern == "1":
            limit = np.interp(self._clearance(), [0.05, E.ZONE_GAP], [E.GENTLE_SPEED, E.MAX_SPEED])
        elif self.govern == "ahead":
            limit = np.interp(self._room_ahead(vel), [0.0, AHEAD], [FLOOR, E.MAX_SPEED])
        else:
            return vel
        speed = np.linalg.norm(vel)
        return vel * (limit / speed) if speed > limit else vel

    def _room_ahead(self, vel):
        reach = scan(self, LIDAR_RAYS, LIDAR_RANGE)
        angles = self.heading + np.arange(LIDAR_RAYS) * 2 * np.pi / LIDAR_RAYS
        hit = reach < LIDAR_RANGE - 1e-6
        seen = self.pos + reach[hit, None] * np.stack([np.cos(angles[hit]), np.sin(angles[hit])], 1)
        self.felt = np.vstack([self.felt, seen])[-FELT:]
        for n in self._contacts(self.pos).values():
            vel = vel - min(vel @ n, 0.0) * n
        speed = np.linalg.norm(vel)
        if speed < 1e-9:
            return np.inf
        u = vel / speed
        r = self.felt - self.pos
        along, side = r @ u, np.abs(r @ [-u[1], u[0]])
        block = (along > 0) & (side < E.RADIUS - 1e-6)
        return (along[block] - np.sqrt(E.RADIUS ** 2 - side[block] ** 2)).min(initial=np.inf)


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


class NestEye:
    def __init__(self, reach):
        self.reach, self.seen_at, self.since = reach, None, 0.0

    def look(self, pos, nest, boxes):
        boxes = np.asarray(boxes, float).reshape(-1, 4)
        if E._sees(pos, nest, boxes, self.reach):
            self.seen_at, self.since = np.array(nest, float), 0.0
        elif self.seen_at is not None:
            self.since += E.DT


def houses(n):
    return list(getattr(homes, os.environ.get("SEEDS", "VALID")))[:n]


def house(seed, level):
    home = homes.make_home(seed, level)
    return people.walkers(home, WALKERS) if WALKERS else people.add(home, PEOPLE)


def people_rays(env, crowd):
    rays = env.pos, env.heading, env.room
    return lidar(*rays, env.boxes, LIDAR_RAYS, LIDAR_RANGE) < lidar(*rays, env.boxes[:len(env.boxes) - crowd], LIDAR_RAYS, LIDAR_RANGE)


def fly(model, home):
    global RNG
    RNG = np.random.default_rng(home["seed"])
    env = SafeEnv(n_boxes=0, held_out=True, senses="v2")
    env.reset(seed=home["seed"])
    env.room, env.boxes = np.array(home["size"], dtype=float), homes.boxes(home)
    env.pos, env.goal = np.array(home["start"], dtype=float), np.array(home["nest"], dtype=float)
    env.vel, env.steps = np.zeros(2), 0
    env.max_steps = round(E.MAX_STEPS * E.BAR_SPEED / E.MAX_SPEED * E.room_scale(env.room)) * int(os.environ.get("TIME", "1"))
    env.nest_seen_at, env.nest_since = None, 0.0
    env._remember_nest()
    plan = mapper.FeelerMap(env.pos, float(os.environ.get("LEAD", "0"))) if OWN_MAP else Planner(env.goal, env.boxes, env.room)
    eye = NestEye(LIDAR_RANGE)
    crowd = len(home.get("people", []))
    walking = any("route" in p for p in home.get("people", []))
    env.walkers = crowd if walking else 0

    def look():
        real = env.goal, env.nest_seen_at, env.nest_since
        if OWN_MAP:
            plan.see(env.pos, env.heading, scan(env, LIDAR_RAYS, LIDAR_RANGE), LIDAR_RANGE, people_rays(env, crowd) if WALKERS else None)
            eye.look(env.pos, env.goal, env.boxes)
            env.goal = plan.next_stop(env.pos, eye.seen_at)
            env.nest_seen_at, env.nest_since = eye.seen_at, eye.since
        else:
            env.goal = plan.next_stop(env.pos)
        env.sight = np.inf
        obs = env._obs()
        env.goal, env.nest_seen_at, env.nest_since = real
        del env.sight
        return obs

    stack = gate.stack_of(model, "v2")
    first = look()
    looks = deque([np.zeros_like(first)] * (stack - 1) + [first], maxlen=stack)
    bumps, hits, steps, touch, person_hard = 0, [], 0, 0, 0
    walk = people.Crowd(home.get("people", []), E.DT)
    first_person = 4 + len(env.boxes) - crowd
    path = [[*map(float, env.pos), float(env.heading), False]]
    walks = [walk.where()] if walking else []
    while True:
        walk.step(env.pos)
        env.boxes[len(env.boxes) - crowd:] = walk.rects
        env.box_vel = np.vstack([np.zeros((len(env.boxes) - crowd, 2)), walk.vel])
        _, _, landed, truncated, info = env.step(model.predict(np.concatenate(list(looks)), deterministic=True)[0])
        looks.append(look())
        steps += 1
        bumps += info["wall_hit"]
        if env.bump:
            hits.append(env.hit_speed)
        near = any(k >= first_person for k in env.in_contact)
        touch += near
        person_hard += bool(near and env.bump and env.hit_speed > E.GENTLE_SPEED)
        path.append([*map(float, env.pos), float(env.heading), bool(info["wall_hit"])])
        if walking:
            walks.append(walk.where())
        if landed or truncated:
            return {"landed": bool(landed), "bumps": int(bumps), "steps": steps, "hits": hits, "clock": env.max_steps,
                    "end": "landed" if landed else "stuck" if env.stuck >= E.STUCK_LOOKS else "clock", "left": float(np.linalg.norm(env.pos - env.goal)),
                    "people": crowd, "touch": int(touch), "person_hard": int(person_hard), "path": path, "walks": walks}


def why(log):
    return "landed" if log["landed"] else "hard hit" if any(h > E.GENTLE_SPEED for h in log["hits"]) else log["end"]


def trip_line(seed, log):
    line = f"trip seed={seed} end={why(log)} steps={log['steps']}/{log['clock']} hard={sum(h > E.GENTLE_SPEED for h in log['hits'])} left={log['left']:.2f}m"
    return line + (f" people={log['people']} touch={log['touch']} person_hard={log['person_hard']}" if PEOPLE or WALKERS else "")


def save(log, home, line, folder):
    out = pathlib.Path(folder) / f"L{home['level']}_seed{home['seed']}.json"
    out.write_text(json.dumps({"seed": home["seed"], "level": home["level"], "dt": E.DT, "size": home["size"], "steps": log["path"], "landed": log["landed"],
                               "bumps": log["bumps"], "people": home.get("people", []), "walks": log["walks"], "line": line}), encoding="utf-8")
    return out


if __name__ == "__main__":
    m = PPO.load(sys.argv[1], device="cpu")
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 200
    print(f"settings: PLANNER={os.environ.get('PLANNER', '')} GOVERN={SafeEnv.govern} LIDAR_RAYS={LIDAR_RAYS} LIDAR_RANGE={LIDAR_RANGE} LIDAR_NOISE={NOISE} LIDAR_DROP={DROP} "
          f"SIGHT_RANGE={E.SIGHT_RANGE} TIME={os.environ.get('TIME', '1')} LEAD={os.environ.get('LEAD', '0')} GAPS={os.environ.get('GAPS', '')} TOL={TOL} "
          f"PEOPLE={PEOPLE} WALKERS={WALKERS} TRIPS={TRIPS} LEVELS={os.environ.get('LEVELS', '0,7,8,9')} SEEDS={os.environ.get('SEEDS', 'VALID')} houses={n} brain={sys.argv[1]}", flush=True)
    for level in map(int, os.environ.get("LEVELS", "0,7,8,9").split(",")):
        t = time.time()
        logs = []
        for s in houses(n):
            home = house(s, level)
            logs.append(fly(m, home))
            line = trip_line(s, logs[-1])
            print(line, flush=True)
            if TRIPS:
                save(logs[-1], home, line, TRIPS)
        ends = [why(l) for l in logs]
        print(f"trips recorded {len(logs)}; miss split: " + ", ".join(f"{k} {ends.count(k)}" for k in ("landed", "hard hit", "stuck", "clock")), flush=True)
        print(f"level {level}: landed {sum(l['landed'] for l in logs)}/{len(logs)}, mean bumps {np.mean([l['bumps'] for l in logs]):.2f}, "
              f"mean steps {np.mean([l['steps'] for l in logs]):.1f}, hard hits/trip {np.mean([sum(h > E.GENTLE_SPEED for h in l['hits']) for l in logs]):.2f}, "
              f"fastest hit {max([max(l['hits'], default=0) for l in logs]):.3f} m/s  ({time.time() - t:.0f}s)", flush=True)
        if PEOPLE or WALKERS:
            crowd = [l["people"] for l in logs]
            print(f"people level {level}: {np.mean(crowd):.2f} per house ({min(crowd)} to {max(crowd)}), trips touching a person {sum(l['touch'] > 0 for l in logs)}/{len(logs)}, "
                  f"steps touching a person {sum(l['touch'] for l in logs)}, hard hits on a person {sum(l['person_hard'] for l in logs)} ({np.mean([l['person_hard'] for l in logs]):.3f} per trip)", flush=True)
