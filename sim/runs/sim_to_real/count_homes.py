"""Counts what the practice homes look like to Belfy, next to the two real Swiss flats saved in sim/data/real_homes.
Run: python count_homes.py [FIRST LAST]   (whole houses, level 9; 43000 to 43499 takes under a minute)"""
import pathlib
import sys

sys.path[:0] = [str(pathlib.Path(__file__).resolve().parents[2] / "python")]

import belfy_env as E
import homes
import numpy as np
import real_home
from lidar import lidar

BODY_R = 0.349
FAR = 3.0
LOOKS = 40
STEP = 0.05


def area(rects):
    r = np.array(rects, float).reshape(-1, 4)
    return float(((r[:, 2] - r[:, 0]) * (r[:, 3] - r[:, 1])).sum())


def looks(size, boxes, inside, dice):
    """What a nose sees from LOOKS random spots with room for her body, facing anywhere."""
    out = []
    while len(out) < LOOKS:
        spot = dice.uniform(BODY_R, np.array(size) - BODY_R)
        if inside(spot) and E._gaps(boxes, spot).min() >= BODY_R:
            out.append(lidar(spot, dice.uniform(-np.pi, np.pi), np.array(size), boxes, 1, 20.0)[0] * 20.0 - BODY_R)
    return out


def ours(first, last):
    rooms, doors, covered, tall, seen = [], [], [], [], []
    for seed in range(first, last + 1):
        home = homes.make_home(seed, 9)
        bed = [r for r in home["rooms"] if min(r[2] - r[0], r[3] - r[1]) > 2]
        floor = area(bed)
        rooms += [area([r]) for r in bed]
        doors += [max(d[2] - d[0], d[3] - d[1]) for d in home["doors"]]
        covered.append(area([f["rect"] for f in home["furniture"]]) / floor)
        tall.append(area([f["rect"] for f, high in zip(home["furniture"], homes.solid(home)) if high]) / floor)
        seen += looks(home["size"], homes.boxes(home), lambda p: any(homes._inside(r, p) for r in home["rooms"]), np.random.default_rng([43, seed]))
    return rooms, doors, covered, tall, seen


def flat(path):
    plan = real_home.load_plan(path)
    house, home, _ = real_home.build(path)
    inner = [e for e in plan["ents"] if e["kind"] == "opening" and e["sub"] == "DOOR"]
    doors = [float(np.hypot(*np.diff(e["rings"][0], axis=0).T).max()) for e in inner]
    glass = [r for w in house["windows"] if w["sill"] < homes.HOLD_HEIGHT < w["top"] for r in w["rects"]]
    seen = looks(home["size"], homes.boxes(home), lambda p: any(homes._inside(r, p) for r in home["rooms"]), np.random.default_rng([43, home["seed"]]))
    return [r["plan_area"] for r in house["rooms"] if r["type"] in ("ROOM", "BEDROOM")], doors, sum(max(r[2] - r[0], r[3] - r[1]) for r in glass), seen


def spread(values):
    low, mid, high = np.percentile(values, (5, 50, 95))
    return f"middle {mid:.2f}, most from {low:.2f} to {high:.2f}"


if __name__ == "__main__":
    first, last = map(int, sys.argv[1:3] or (43_000, 43_499))
    rooms, doors, covered, tall, seen = ours(first, last)
    print(f"{last - first + 1} homes from {first}, level 9, {len(rooms)} rooms, {len(doors)} doors")
    print(f"room size m2: {spread(rooms)}\ndoor gap m: {spread(doors)}, none shut, none has a door in it")
    print(f"floor under furniture: {spread(covered)}\nfloor under things tall enough to touch her: {spread(tall)}")
    print(f"nose to first thing m: {spread(seen)}, past {FAR:.0f} m {np.mean(np.array(seen) > FAR):.0%}")
    for path in real_home.plans():
        sizes, gaps, glass, seen = flat(path)
        print(f"real flat {pathlib.Path(path).stem}: bedrooms m2 {np.round(sizes, 1).tolist()}, door holes m {np.round(gaps, 2).tolist()}, "
              f"glass at her height {glass:.1f} m along the walls, nose to first thing m: {spread(seen)}, past {FAR:.0f} m {np.mean(np.array(seen) > FAR):.0%}")
