"""Fly pilots through the household homes and write down, house by house, what each one saw and bumped, always with the firmware reflex on.
Run: python house_by_house.py practice OUT.csv PILOT [PILOT ...]     (level 11, seeds 10000 to 10039)
     python house_by_house.py valid OUT.csv PILOT [PILOT ...]        (level 11, seeds 2000 to 2199, only for the run in PREREG.md)
A PILOT is forward, random, idle, rule, or a .json file: a trained brain or a pilot's knobs. The last one is compared with every other one.
Every house is flown once in each room air, with the same start and the same air for every pilot. A house's score is its average over the airs.
A touch is her skin within 1 cm of a piece she was away from for the last second. All walls count as one piece.
The plus and minus is the 95% range of the average gap, one vote a house."""
import collections
import csv
import json
import os
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "python"), str(HERE.parents[2] / "robot")]

import belfy_env as E
import homes
import numpy as np
from brain import Brain
from fast import FastEnv
from pilot import Pilot
from rule import Rule
from score import rooms_visited

AIRS = (0.0, 0.05, 0.10, 0.15)
LEVEL = int(os.environ.get("LEVEL", homes.HOUSEHOLD))
SEEDS = {"practice": range(10_000, 10_040), "valid": homes.VALID}
SKIN, APART_TICKS = 0.01, 4
COUNTS = ("floor", "rooms", "touches", "hits")


def ready(home):
    """The home with its boxes, what each box is, and every spot she can reach from its start with the straight distance to its nest.
    A trip starts on one of those spots. The env's own walking map takes seconds a house, and here only the start needs one."""
    size, boxes = tuple(home["size"]), homes.boxes(home)
    axes = E._axes(size)
    gx, gy = np.meshgrid(*axes, indexing="ij")
    reached = homes._flood(E.free_grid(boxes, size), *(int(np.argmin(np.abs(a - c))) for a, c in zip(axes, home["start"])))
    away = np.where(reached, np.hypot(gx - home["nest"][0], gy - home["nest"][1]), np.inf)
    solid = [p["type"] for p, s in zip(home["furniture"], homes.solid(home)) if s]
    return {**home, "boxes": boxes.tolist(), "names": ["wall"] * len(home["walls"]) + solid, "map": (away, np.stack([gx, gy], -1))}


def player(name):
    if name.endswith(".json"):
        made = Pilot(name) if "knobs" in json.loads(pathlib.Path(name).read_text(encoding="utf-8")) else Brain(name)
        return lambda obs, rng: made.pick(obs)
    rule = Rule()
    return {"forward": lambda obs, rng: E.FORWARD, "idle": lambda obs, rng: E.IDLE, "random": lambda obs, rng: int(rng.integers(5)),
            "rule": lambda obs, rng: rule.pick(obs)}[name]


def fly(home, pick, air, held_out=False):
    env, rng = FastEnv(homes=[home], held_out=held_out, air=air), np.random.default_rng(home["seed"])
    obs, _ = env.reset(seed=home["seed"])
    names, touched, hit, last, trail, late, tick = [*home["names"], "wall"], collections.Counter(), collections.Counter(), {}, [env.pos], False, 0
    while not late:
        obs, _, _, late, info = env.step(pick(obs, rng))
        gaps = np.append(E._gaps(env.boxes, env.pos) if len(env.boxes) else [], min(*env.pos, *(env.room - env.pos))) - env.radius
        for k in np.flatnonzero(gaps < SKIN):
            thing = "wall" if names[k] == "wall" else k
            if tick - last.get(thing, -APART_TICKS) >= APART_TICKS:
                touched[names[k]] += 1
            last[thing] = tick
        if info["hard"]:
            hit[names[int(np.argmin(gaps))]] += info["hard"]
        trail.append(env.pos)
        tick += 1
    return {"floor": env.floor_seen(), "rooms": rooms_visited(home["rooms"], trail), "touches": sum(touched.values()), "hits": sum(hit.values()),
            "touched": dict(touched), "hit": dict(hit)}


def per_house(rows, name, count, air=None):
    by = collections.defaultdict(list)
    for r in rows:
        if r["pilot"] == name and air in (None, r["air"]):
            by[r["seed"]].append(r[count])
    return np.array([np.mean(by[s]) for s in sorted(by)])


def report(rows, names):
    lines = []
    for air in (*AIRS, None):
        for name in names:
            floor, rooms, touches, hits = (per_house(rows, name, c, air).mean() for c in COUNTS)
            where = "all airs    " if air is None else f"air {air:.2f} m/s"
            lines.append(f"{where} {name:12s} floor {floor:5.2f} m2, rooms {rooms:.2f}, touches {touches:.2f}, hard hits {hits:.3f} a trip")
    for name in names:
        for what in ("touched", "hit"):
            things = sum((collections.Counter(r[what]) for r in rows if r["pilot"] == name), collections.Counter())
            lines.append(f"{name:12s} {'touched most' if what == 'touched' else 'hit hard most'}: " + ", ".join(f"{k} {n}" for k, n in things.most_common(6)))
    for name in names[:-1]:
        for air in (*AIRS, None):
            gaps = [per_house(rows, names[-1], c, air) - per_house(rows, name, c, air) for c in COUNTS]
            words = ", ".join(f"{c} {g.mean():+.2f} +-{1.96 * g.std(ddof=1) / len(g) ** 0.5:.2f}" for c, g in zip(COUNTS, gaps))
            better, worse = int((gaps[0] > 0).sum()), int((gaps[0] < 0).sum())
            lines.append(f"{names[-1]} minus {name}, {'all airs' if air is None else f'air {air:.2f}'}: {words} | more floor in {better} houses, less in {worse}")
    return lines


def main(which, out, *pilots):
    names = [pathlib.Path(p).stem for p in pilots]
    picks, rows = [player(p) for p in pilots], []
    for seed in SEEDS[which]:
        home = ready(homes.make_home(seed, LEVEL))
        for air in AIRS:
            for name, pick in zip(names, picks):
                rows.append({"seed": seed, "air": air, "pilot": name, **fly(home, pick, air, which == "valid")})
    with open(out, "w", encoding="utf-8", newline="") as f:
        sheet = csv.writer(f, lineterminator="\n")
        sheet.writerow(["house", "air_m_s", "pilot", "floor_m2", "rooms", "touches", "hard_hits", "what she hit hard"])
        for r in rows:
            sheet.writerow([r["seed"], r["air"], r["pilot"], round(r["floor"], 4), r["rooms"], r["touches"], r["hits"], " ".join(f"{k}:{n}" for k, n in r["hit"].items())])
    print(f"level {LEVEL}, houses {SEEDS[which][0]} to {SEEDS[which][-1]}, {len(rows)} trips of 3 minutes")
    print("\n".join(report(rows, names)))


if __name__ == "__main__":
    main(*sys.argv[1:])
