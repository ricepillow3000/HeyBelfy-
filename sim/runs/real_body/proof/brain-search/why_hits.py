"""Where the rule's hard hits land, and if a sensor saw that same wall or box first. Run: python why_hits.py
(practice houses 10200 to 10399, never the sealed ones). Seen means the middle of a beam lands on it inside the sensor's range, noise and dropouts left out."""
import math
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "python"), str(HERE.parents[2] / "robot")]

import numpy as np
from fast import FastEnv, ray
from real_body import MEDIUM_M, TICK, pool
from rule import Rule

LOOKS = round(10 / TICK) + 1


def spots(env, point):
    """The closest point to her on each thing: the 4 outer walls, then every box."""
    x, y = point
    walls = [[0, y], [env.room[0], y], [x, 0], [x, env.room[1]]]
    return np.vstack([walls, np.clip(point, env.boxes[:, :2], env.boxes[:, 2:])]) if len(env.boxes) else np.array(walls)


def blind_side(env, pos, heading, thing):
    way = spots(env, pos)[thing] - pos
    side = np.degrees((np.arctan2(way[1], way[0]) - heading + np.pi) % (2 * np.pi) - np.pi)
    return bool(side < -13.5 or side > 58.5)


def aimed(env, pos, heading, thing):
    """Does her front or left beam land on this thing?"""
    for angle in (heading, heading + math.pi / 4):
        far = ray(*pos, angle, env.room, env.boxes, MEDIUM_M + env.radius)
        end = pos + far * np.array([math.cos(angle), math.sin(angle)])
        if far < MEDIUM_M + env.radius and np.linalg.norm(spots(env, end)[thing] - end) < 1e-6:
            return True
    return False


if __name__ == "__main__":
    for level in (0, 9):
        for air in (0.0, 0.05, 0.10):
            rule, hits, trips = Rule(), [], pool(range(10_200, 10_400), [level])
            for home in trips:
                env, late = FastEnv(homes=[home], air=air), False
                obs, _ = env.reset(seed=home["seed"])
                path = [(env.pos, env.heading)]
                while not late:
                    obs, _, _, late, info = env.step(rule.pick(obs))
                    path.append((env.pos, env.heading))
                    if info["hard"]:
                        thing = np.linalg.norm(spots(env, env.pos) - env.pos, axis=1).argmin()
                        seen = [aimed(env, *at, thing) for at in path[-LOOKS:]]
                        hits.append((blind_side(env, *path[-1], thing), seen[-1], any(seen)))
            blind, now, lately = np.array(hits or np.zeros((0, 3)), int).sum(0)
            print(f"L{level} draft {air:.2f}: {len(trips)} trips, {len(hits)} hard hits, {blind} on a side no sensor points at, "
                  f"{now} with that same wall or box in a beam at the hit, {lately} in a beam in the last 10 seconds", flush=True)
