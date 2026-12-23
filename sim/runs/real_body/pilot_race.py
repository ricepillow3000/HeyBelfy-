"""Fly the pilot next to her brain, random moves, always forward and the earlier hand rule, on the same homes with the same body.
Run: python pilot_race.py FIRST LAST CONDITION PLAYER [PLAYER ...]   (BODY=copy_of_body.json flies that body instead, for example with a left sensor)
PLAYER is pilot, brain, random, forward, or old: rule.py from john/household-brain-prototype-1, with its folder on PYTHONPATH.
Every line gives floor seen, hard hits, soft touches and share of time flapping, a trip, each with its 95% range."""
import os
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "python"), str(HERE.parents[2] / "robot")]

import numpy as np
from brain import Brain
from pilot import Pilot
from real_body import GENTLE, RealBodyEnv, pool

PRACTICE = range(10_000, 20_000)
AIR = 0.05
CONDITIONS = {"middle": {}, "guessed": {"shake": True}, "bad": {"bad": 0.01}, "both": {"shake": True, "bad": 0.01}}


class RaceEnv(RealBodyEnv):
    """Her real body that also counts soft touches, and can read 0 (a broken reading) on a share of her front readings."""

    def __init__(self, bad=0.0, **room):
        super().__init__(air=AIR, body_path=os.environ.get("BODY"), **room)
        self.bad, self.touches, self.luck = bad, 0, np.random.default_rng(0)

    def reset(self, seed=None, options=None):
        looks, info = super().reset(seed=seed, options=options)
        self.draft, self.touches, self.luck = (AIR, *self.draft[1:]), 0, np.random.default_rng([7, seed or 0])
        return looks, info

    def _collide(self, prev, facing):
        speed = super()._collide(prev, facing)
        self.touches += 0 < speed <= GENTLE
        return speed

    def _read(self):
        read = super()._read()
        if self.bad and self.luck.random() < self.bad:
            read[0] = 0.0
        return read


def trip(env, pick, seed):
    looks, _ = env.reset(seed=seed)
    hits, flaps, late = 0, 0, False
    while not late:
        move = pick(looks)
        looks, _, _, late, info = env.step(move)
        hits, flaps = hits + info["hard"], flaps + (move != 0)
    return env.floor_seen(), hits, env.touches, flaps / env.ticks


def players(name, seed):
    own = [11, seed]
    dice = np.random.default_rng(own)
    if name == "old":
        from rule import Rule
        return Rule().pick
    return {"pilot": Pilot(seed=own).pick, "brain": BRAIN.pick, "random": lambda looks: int(dice.integers(5)), "forward": lambda looks: 1}[name]


def line(trips):
    trips = np.array(trips, float)
    mid, wide = trips.mean(axis=0), 1.96 * trips.std(axis=0, ddof=1) / len(trips) ** 0.5
    each = [f"{word} {m:.{n}f} +-{w:.{n}f}" for word, m, w, n in zip(("floor", "hard hits", "soft touches", "flapping"), mid, wide, (2, 4, 1, 3))]
    return f"{len(trips)} trips, {', '.join(each)}, {trips[:, 1].sum():.0f} hard hits in {(trips[:, 1] > 0).sum()} trips"


BRAIN = Brain(HERE / "real_body_brain.json")

if __name__ == "__main__":
    first, last, condition, names = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3], sys.argv[4:]
    if first not in PRACTICE or last not in PRACTICE:
        raise SystemExit("practice homes only, 10000 to 19999")
    for level in (0, 9):
        homes = pool(range(first, last + 1), [level])
        for name in names:
            print(f"{condition} L{level} {name}: {line([trip(RaceEnv(homes=[h], **CONDITIONS[condition]), players(name, h['seed']), h['seed']) for h in homes])}", flush=True)
