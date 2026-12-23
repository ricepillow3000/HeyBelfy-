"""Where the rule's hard hits land. Run: python why_hits.py   (practice houses 10200 to 10399, never the sealed ones)"""
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "python"), str(HERE.parents[2] / "robot")]

import numpy as np
from fast import FastEnv
from real_body import pool
from rule import Rule


def nearest(env):
    x, y = env.pos
    spots = np.vstack([[[0, y], [env.room[0], y], [x, 0], [x, env.room[1]]], np.clip(env.pos, env.boxes[:, :2], env.boxes[:, 2:])])
    way = spots[np.linalg.norm(spots - env.pos, axis=1).argmin()] - env.pos
    return way / np.linalg.norm(way)


for level in (0, 9):
    for air in (0.0, 0.05, 0.10):
        rule, hits, trips = Rule(), [], pool(range(10_200, 10_400), [level])
        for home in trips:
            env, late = FastEnv(homes=[home], air=air), False
            obs, _ = env.reset(seed=home["seed"])
            while not late:
                speed, move = np.linalg.norm(env.vel), rule.pick(obs)
                obs, _, _, late, info = env.step(move)
                if info["hard"]:
                    way = nearest(env)
                    hits.append((np.degrees((np.arctan2(way[1], way[0]) - env.heading + np.pi) % (2 * np.pi) - np.pi), speed))
        side, speed = np.array(hits or np.zeros((0, 2))).reshape(-1, 2).T
        blind = (side < -13.5) | (side > 58.5)
        print(f"L{level} draft {air:.2f}: {len(trips)} trips, {len(hits)} hard hits, {blind.sum()} where neither sensor points, "
              f"speed just before {np.median(speed) if len(speed) else 0:.3f} m/s", flush=True)
