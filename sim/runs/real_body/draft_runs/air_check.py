"""Is real_body.py's steady room-wide draft honest enough? (HB-395) Practice houses 10200 to 10299 only.
Run: python air_check.py [body.json]
Flies drafts.py's two trips in three kinds of air at the same speed:
  steady: real_body.py as it is, the speed everywhere, its direction wandering slowly.
  gusty:  the same, with the speed shaken by gusts: turbulence intensity TU, gusts lasting about GUST_S
          (GUESS from ISO 7730's draft model, which uses 40% when the room's turbulence is unknown).
  vent:   no room draft, one vent blowing straight out from the wall or furniture next to her charger, the speed at the
          charger and fading to about a third of it VENT_M away (GUESS for a wall vent or a cold window).
"""
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

import drafts
import numpy as np
import score
from real_body import DT, RealBodyEnv, pool

TU = 0.4
GUST_S = 2.0
VENT_M = 1.0
SPEEDS = (0.05, 0.1)


class Gusty(RealBodyEnv):
    def reset(self, seed=None, options=None):
        out = super().reset(seed=seed, options=options)
        self.gust, self.gust_rng, self.steady = 0.0, np.random.default_rng(seed), self.draft[0]
        return out

    def _fly(self, power):
        self.gust += -self.gust * DT / GUST_S + np.sqrt(2 * DT / GUST_S) * self.gust_rng.normal()
        self.draft = (self.steady * max(1 + TU * self.gust, 0.0), *self.draft[1:])
        return super()._fly(power)


class Vent(RealBodyEnv):
    def reset(self, seed=None, options=None):
        out = super().reset(seed=seed, options=options)
        self.peak = self.draft[0]
        edges = [np.clip(self.goal, b[:2], b[2:]) for b in self.boxes]
        edges += [np.array([0.0, self.goal[1]]), np.array([self.room[0], self.goal[1]]), np.array([self.goal[0], 0.0]), np.array([self.goal[0], self.room[1]])]
        wall = min(edges, key=lambda p: np.linalg.norm(self.goal - p))
        self.out = (self.goal - wall) / np.linalg.norm(self.goal - wall)
        return out

    def _fly(self, power):
        speed = self.peak * np.exp(-np.linalg.norm(self.pos - self.goal) / VENT_M)
        self.draft = (speed, float(np.arctan2(self.out[1], self.out[0])), np.full(2, np.inf), np.zeros(2))
        return super()._fly(power)


def explore(home, room, brain, env_class):
    env = env_class(homes=[home], **room)
    obs, _ = env.reset(seed=home["seed"])
    hits, late = 0, False
    while not late:
        obs, _, _, late, info = env.step(brain.pick(obs))
        hits += info["hard"]
    return env.floor_seen(), hits


if __name__ == "__main__":
    body_path = sys.argv[1] if len(sys.argv) > 1 else None
    brain = score.load(score.BRAIN)
    print(f"settings: practice seeds 10200-10299 levels {drafts.LEVELS} speeds {SPEEDS} tu {TU} gust_s {GUST_S} vent_m {VENT_M} home_s {drafts.HOME_S} "
          f"brain sha256 {drafts.sha(score.BRAIN)} body {body_path or 'body.json'} sha256 {drafts.sha(body_path or HERE.parent / 'body.json')}", flush=True)
    for level in drafts.LEVELS:
        houses = pool(range(10_200, 10_300), [level])
        for speed in SPEEDS:
            room = {"air": speed, "body_path": body_path}
            for name, kind in (("steady", RealBodyEnv), ("gusty", Gusty), ("vent", Vent)):
                land, home_hits, took = np.array([drafts.go_home(h, False, room, kind) for h in houses]).mean(axis=0)
                floor, hits = np.array([explore(h, room, brain, kind) for h in houses]).mean(axis=0)
                print(f"L{level} {speed:.2f} m/s {name}: {len(houses)} houses | home: landed {land:.0%}, hard hits {home_hits:.3f} per trip, "
                      f"mean {took:.0f} s | explore: hard hits {hits:.3f} per trip, floor seen {floor:.2f} m2 per trip", flush=True)
