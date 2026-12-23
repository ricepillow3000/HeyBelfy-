"""How strong a room draft can Belfy beat back to her charger? (HB-395)
Run: python drafts.py practice [DRAFT ...] [body.json]   drafts (0 to 0.25 m/s) on practice houses 10200 to 10299, levels 0 and 9
     python drafts.py patient [DRAFT ...] [body.json]    the same with the patient pilot
     python drafts.py valid DRAFT [body.json]             one draft on VALID houses 2000 to 2199 (PREREG.md, the HB-395 line)
     PY=path/to/sim/.venv/Scripts/python.exe bash draft_runs/run_practice.sh   reruns every practice file in draft_runs
Each house gets two trips from the same start in the same draft:
  explore: today's laptop brain (real_body_brain.json) flies 180 s, as in score.py: floor seen and hard hits.
  home: a pilot who knows where she and her charger (the house's nest) are backs her along the shortest walk to it,
        through the firmware reflex at the laptop's 0.6 power. She lands when any balloon's middle comes within
        GOAL_RADIUS of the nest, and she gets HOME_S seconds to do it.
        The patient pilot also knows the draft: while it blows against her way home faster than WAIT x her top speed
        through the air, she backs into it and holds instead, and goes home when it eases or turns.
"""
import hashlib
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "python"), str(HERE.parents[2] / "robot")]

import belfy_env as E
import numpy as np
import score
from real_body import DT, TICK, RealBodyEnv, pool

DRAFTS = (0.0, 0.05, 0.1, 0.15, 0.2, 0.25)
LEVELS = (0, 9)
HOME_S = 600
LOOK_M = 0.6
WAIT = 0.6
TU = 0.4
GUST_S = 2.0


class Gusty(RealBodyEnv):
    def reset(self, seed=None, options=None):
        out = super().reset(seed=seed, options=options)
        self.gust, self.gust_rng, self.steady = 0.0, np.random.default_rng(seed), self.draft[0]
        return out

    def _fly(self, power):
        self.gust += -self.gust * DT / GUST_S + np.sqrt(2 * DT / GUST_S) * self.gust_rng.normal()
        self.draft = (self.steady * max(1 + TU * self.gust, 0.0), *self.draft[1:])
        return super()._fly(power)


def aim(env):
    d, rep = env._dmap
    if np.linalg.norm(env.goal - env.pos) < LOOK_M:
        return env.goal
    near = np.isfinite(d) & (np.linalg.norm(rep - env.pos, axis=-1) < LOOK_M)
    return rep.reshape(-1, 2)[np.argmin(np.where(near, d, np.inf))] if near.any() else env.goal


def air(env):
    speed, start, periods, phases = env.draft
    angle = start + np.sin(2 * np.pi * env.clock / periods + phases).sum()
    return speed * np.array([np.cos(angle), np.sin(angle)])


def patient(env):
    way, wind = aim(env) - env.pos, air(env)
    top = np.sqrt(env.body["default_power"] * env.physics.thrust / env.physics.drag)
    return pilot(env, way if -wind @ way / np.linalg.norm(way) < WAIT * top else -wind)


def pilot(env, push=None):
    way = aim(env) - env.pos if push is None else push
    off = (np.arctan2(way[1], way[0]) + np.pi - env.heading + np.pi) % (2 * np.pi) - np.pi
    brake = 0.36 * env.physics.spin_top / env.physics.spin_up
    want = np.sign(off) * min(np.sqrt(2 * brake * abs(off)), 0.2)
    if -env.spin < want - 0.01:
        return E.LEFT
    if -env.spin > want + 0.01:
        return E.RIGHT
    return E.BACK if abs(off) < 0.5 else E.IDLE


def landed(env):
    return bool(np.linalg.norm(env._balloons(env.pos, env.heading) - env.goal, axis=1).min() < E.GOAL_RADIUS)


def go_home(home, held_out, room, env_class=RealBodyEnv, steer=pilot):
    env = env_class(homes=[home], held_out=held_out, **room)
    env.reset(seed=home["seed"])
    hits = 0
    while env.ticks * TICK < HOME_S:
        if landed(env):
            return 1.0, hits, env.ticks * TICK
        hits += env.step(steer(env))[4]["hard"]
    return 0.0, hits, HOME_S


def sweep(seeds, drafts, valid, body_path, steer=pilot):
    brain = score.load(score.BRAIN)
    pick = lambda obs, rng: brain.pick(obs)
    for level in LEVELS:
        houses = pool(seeds, [level])
        for draft in drafts:
            room = {"air": draft, "body_path": body_path}
            floor, hits, _ = np.array([score.trip(h, pick, valid, room) for h in houses]).mean(axis=0)
            land, home_hits, took = np.array([go_home(h, valid, room, steer=steer) for h in houses]).mean(axis=0)
            yield level, draft, len(houses), land, home_hits, took, hits, floor


def sha(path):
    return hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()[:16]


if __name__ == "__main__":
    valid = sys.argv[1] == "valid"
    numbers = [float(a) for a in sys.argv[2:] if not a.endswith(".json")]
    drafts = tuple(numbers) or DRAFTS
    if valid and len(numbers) != 1:
        sys.exit("valid scores one draft, the one PREREG.md names")
    rest = [a for a in sys.argv[2:] if a.endswith(".json")]
    body_path = rest[0] if rest else None
    steer = patient if sys.argv[1] == "patient" else pilot
    seeds = range(2000, 2200) if valid else range(10_200, 10_300)
    print(f"settings: {sys.argv[1]} seeds {seeds.start}-{seeds.stop - 1} levels {LEVELS} drafts {drafts} home_s {HOME_S} pilot {steer.__name__} wait {WAIT} "
          f"brain {score.BRAIN.name} sha256 {sha(score.BRAIN)} body {body_path or 'body.json'} sha256 {sha(body_path or HERE / 'body.json')}", flush=True)
    for level, draft, n, land, home_hits, took, hits, floor in sweep(seeds, drafts, valid, body_path, steer):
        print(f"L{level} draft {draft:.2f} m/s: {n} houses | home: landed {land:.0%}, hard hits {home_hits:.3f} per trip, "
              f"mean {took:.0f} s | explore: hard hits {hits:.3f} per trip, floor seen {floor:.2f} m2 per trip", flush=True)
