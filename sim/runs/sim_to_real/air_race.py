"""Does air that turns at the walls change what the simple pilot does? Each home flies twice, from the same start with the same draft speed.
Run: python air_race.py FIRST LAST DRAFT   (level 9, her front sensor only; the rule is in HOMES.md)"""
import pathlib
import sys

RUNS = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(RUNS / "real_body"), str(RUNS.parent / "python")]

import numpy as np
from fast import FastEnv
from pilot import Pilot
from real_body import SUBSTEPS, pool

WORDS = "floor m2", "hard hits", "share of time touching", "meters flown", "air speed she felt"


def trip(home, draft, swirl):
    env, pilot = FastEnv(homes=[home], air=draft, swirl=swirl), Pilot(seed=[11, home["seed"]])
    looks, _ = env.reset(seed=home["seed"])
    hard = touch = flown = felt = late = 0
    while not late:
        was = env.pos
        looks, _, _, late, info = env.step(pilot.pick(looks))
        hard, touch = hard + info["hard"], touch + info["contacts"]
        flown, felt = flown + np.hypot(*(env.pos - was)), felt + env.air_now[0]
    return env.floor_seen(), hard, touch / env.ticks / SUBSTEPS, flown, felt / env.ticks


def line(values):
    return f"{values.mean():.3f} +-{1.96 * values.std(ddof=1) / len(values) ** 0.5:.3f}"


if __name__ == "__main__":
    first, last, draft = int(sys.argv[1]), int(sys.argv[2]), float(sys.argv[3])
    homes = pool(range(first, last + 1), [9])
    off, on = (np.array([trip(h, draft, swirl) for h in homes], float) for swirl in (False, True))
    print(f"{len(homes)} homes {first} to {last}, draft {draft} m/s, trips with a hard hit: off {(off[:, 1] > 0).mean():.0%}, on {(on[:, 1] > 0).mean():.0%}")
    for k, word in enumerate(WORDS):
        print(f"{word}: off {line(off[:, k])}, on {line(on[:, k])}, on minus off {line(on[:, k] - off[:, k])}")
