"""Does the air in home_air.py change what happens to Belfy? Each home flies with the old straight wind and with the new air, from the same start.
Run: python air_race.py FIRST LAST AIR   (level 9, her front sensor only, 10 minutes; the rule is in HOMES.md)
HomeAir gives today's fast simulator the new air without changing it. The wind is worked out once a look, every 0.3 s."""
import pathlib
import sys

RUNS = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(RUNS / "real_body"), str(RUNS.parent / "python")]

import belfy_env as E
import home_air
import numpy as np
from fast import FastEnv
from pilot import Pilot
from real_body import TICK, pool

REAL_DOOR = 0.71
SECONDS = 600


class HomeAir(FastEnv):
    def reset(self, seed=None, options=None):
        out = super().reset(seed=seed, options=options)
        self.waves = home_air.draw(self.np_random.spawn(1)[0])
        return out

    def step(self, action):
        x, y = home_air.wind(*self.pos, self.radius, self.now[10], self.draft[0], self.waves, self.room, self.boxes)
        self.air_now[:] = np.hypot(x, y), np.arctan2(y, x), np.inf, np.inf, 0, 0
        return super().step(action)


def narrower(home, wide=REAL_DOOR):
    """The same home with every door this wide, like a real bedroom door, not 0.90 m."""
    jambs = []
    for x0, y0, x1, y1 in home["doors"]:
        x, y = ((x1 - x0 - wide) / 2, y1 - y0) if x1 - x0 > y1 - y0 else (x1 - x0, (y1 - y0 - wide) / 2)
        jambs += [[x0, y0, x0 + x, y0 + y], [x1 - x, y1 - y, x1, y1]]
    return {**{k: v for k, v in home.items() if k != "map"}, "boxes": [*home["boxes"], *jambs]}


def trip(env, home, pick):
    """New rooms with her whole body in them, like the race counts them, then floor seen and hard hits. pick is a move or a pilot's."""
    looks, _ = env.reset(seed=home["seed"])
    rooms, r, been, hard = np.array(home["rooms"]), env.radius - 1e-6, [], 0
    for _ in range(round(SECONDS / TICK)):
        looks, _, _, _, info = env.step(pick(looks) if callable(pick) else pick)
        inside = np.flatnonzero((rooms[:, :2] + r <= env.pos).all(1) & (env.pos <= rooms[:, 2:] - r).all(1))
        been += [k for k in inside if k not in been]
        hard += info["hard"]
    return max(len(been) - 1, 0), env.floor_seen(), hard


def rooms_reached(env, home, pick):
    return trip(env, home, pick)[0]


def line(values):
    return f"{values.mean():.3f} +-{1.96 * values.std(ddof=1) / len(values) ** 0.5:.3f}"


if __name__ == "__main__":
    first, last, air = int(sys.argv[1]), int(sys.argv[2]), float(sys.argv[3])
    homes = pool(range(first, last + 1), [9])
    print(f"{len(homes)} homes {first} to {last}, {air} m/s, {SECONDS} s trips")
    for doors, team in (("0.90 m doors", homes), (f"{REAL_DOOR} m doors", [narrower(h) for h in homes])):
        for who in ("never moves", "always forward", "simple pilot"):
            for name, kind in (("straight", FastEnv), ("home air", HomeAir)):
                got = []
                for home in team:
                    pick = {"never moves": E.IDLE, "always forward": E.FORWARD}.get(who) if who != "simple pilot" else Pilot(seed=[11, home["seed"]]).pick
                    got.append(trip(kind(homes=[home], air=air), home, pick))
                rooms, floor, hard = np.array(got, float).T
                print(f"{doors}, {who}, {name}: new rooms {line(rooms)}, floor {line(floor)}, trips with a hard hit {(hard > 0).mean():.1%}", flush=True)
