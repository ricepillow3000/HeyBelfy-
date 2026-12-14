"""Procedural bedrooms: one seed gives one layout dict that Python, Godot and Blender all read."""
import copy
import functools
import json
import math
import pathlib

import numpy as np

import belfy_env as E

LEVELS = 5
EXAM = range(1000, 1100)
VALID = range(2000, 2200)
FIRST_TRAIN_SEED = 10_000
FIXTURE_SEEDS = (1, 2, 3)
OUT = pathlib.Path(__file__).resolve().parents[1] / "godot" / "fixtures" / "homes.json"
PIECES = (("bed", 1, 1.05, 2.09), ("nightstand", 2, 0.40, 0.48), ("desk", 2, 1.05, 0.50), ("chair", 3, 0.70, 0.70),
          ("bookshelf", 3, 0.80, 0.28), ("dresser", 4, 1.60, 0.48), ("pc_tower", 5, 0.23, 0.45), ("figure_shelf", 5, 0.40, 0.28))
TALL = ("bookshelf", "figure_shelf")
APART = 150
WALL, DOOR = 10, 90
TRIES = 50


def _overlap(a, b):
    return min(a[2], b[2]) - max(a[0], b[0]) > E.TOUCH and min(a[3], b[3]) - max(a[1], b[1]) > E.TOUCH


def _long_side(rect):
    return max(rect[2] - rect[0], rect[3] - rect[1])


def _against(wall, t, a, near, far, w, h):
    return {"S": [t, near, t + a, far], "N": [t, h - far, t + a, h - near], "W": [near, t, far, t + a], "E": [w - far, t, w - near, t + a]}[wall]


def _fits(rect, taken, points, w, h):
    box = [v / 100 for v in rect]
    return (rect[0] >= 0 and rect[1] >= 0 and rect[2] <= w and rect[3] <= h and not any(_overlap(rect, r) for r in taken)
            and all(E.BlankRoomEnv._gap(box, p) >= E.BOX_CLEARANCE for p in points))


def _keepout(rect, gap):
    return [rect[0] - gap, rect[1] - gap, rect[2] + gap, rect[3] + gap]


def _spots(rng, name, a, made):
    """Where this piece may go, as (wall, offset along the wall, gap from the wall), in the order to try."""
    if name == "chair":
        desk = made["desk"]
        return [(desk["wall"], desk["t"] + (desk["a"] - a) // 2, desk["d"])]
    if name in ("nightstand", "pc_tower"):
        base = made["bed" if name == "nightstand" else "desk"]
        sides = [base["t"] - a, base["t"] + base["a"]]
        return [(base["wall"], sides[i], 0) for i in rng.permutation(2)]
    walls = [x for x in "NESW" if name != "desk" or x != made["bed"]["wall"]]
    return [(walls[int(rng.integers(len(walls)))], None, 0) for _ in range(TRIES)]


def _furnish(rng, w, h, points, taken=()):
    """Every piece in order, or None if one has no spot. Whatever is in taken stays clear."""
    made, taken, furniture = {}, list(taken), []
    for name, level, width, depth in PIECES:
        a, d = round(width * 100), round(depth * 100)
        for wall, t, near in _spots(rng, name, a, made):
            if t is None:
                t = int(rng.integers((w if wall in "NS" else h) - a + 1))
            rect = _against(wall, t, a, near, near + d if name == "chair" else d, w, h)
            if _fits(rect, taken, points, w, h):
                made[name] = {"wall": wall, "t": t, "a": a, "d": d}
                taken.append(rect)
                furniture.append({"type": name, "rect": [v / 100 for v in rect], "wall": wall, "level": level})
                break
        else:
            return None
    return furniture


def _door(rng, w, h):
    """The doorway the bedroom keeps clear from day one: a 0.9 m spot on the east or north wall, as a cm rect."""
    if rng.integers(2):
        s = int(rng.integers(5, (w - DOOR - 25) // 5 + 1)) * 5
        return [s, h, s + DOOR, h + WALL]
    s = int(rng.integers(5, (h - DOOR - 25) // 5 + 1)) * 5
    return [w, s, w + WALL, s + DOOR]


def _poster_at(wall, off, w, h):
    return {"N": [w // 2 + off, h], "S": [w // 2 + off, 0], "E": [w, h // 2 + off], "W": [0, h // 2 + off]}[wall]


def _inside(rect, p):
    return rect[0] <= p[0] <= rect[2] and rect[1] <= p[1] <= rect[3]


def _decor(rng, furniture, w, h, keep):
    index = {p["type"]: i for i, p in enumerate(furniture)}
    decor = [{"type": "rug", "level": 4, "rect": [w // 5 / 100, h // 5 / 100, (w - w // 5) / 100, (h - h // 5) / 100]}]
    decor += [{"type": t, "level": 5, "on": index[on]} for t, on in
              (("books", "bookshelf"), ("figures", "figure_shelf"), ("monitor", "desk"), ("keyboard", "desk"), ("lamp", "nightstand"))]
    free = [x for x in "NESW" if not any(p["wall"] == x and p["type"] in TALL for p in furniture)]
    for i in rng.permutation(len(free))[:2]:
        wall = free[i]
        long = w if wall in "NS" else h
        for span in (range(-50, 51), range(25 - long // 2, long // 2 - 24)):
            offs = [o for o in span if not _inside(keep, _poster_at(wall, o, w, h))]
            if offs:
                break
        decor.append({"type": "poster", "level": 5, "wall": wall, "at": [v / 100 for v in _poster_at(wall, offs[int(rng.integers(len(offs)))], w, h)]})
    return decor


def _at_level(full, level):
    keep = {k: [x for x in full[k] if x["level"] <= level] for k in ("furniture", "decor")}
    return {**full, "level": level, **keep}


@functools.lru_cache(maxsize=256)
def _room(seed):
    rng = np.random.default_rng(seed)
    for _ in range(TRIES):
        w, h = int(rng.integers(70, 101)) * 5, int(rng.integers(70, 91)) * 5
        keep = _keepout(_door(rng, w, h), 30)
        start, nest = ([int(rng.integers(50, w - 50 + 1)) / 100, int(rng.integers(50, h - 50 + 1)) / 100] for _ in range(2))
        furniture = None if math.dist(start, nest) * 100 < APART else _furnish(rng, w, h, (start, nest), taken=[keep])
        if furniture:
            full = {"seed": seed, "level": LEVELS, "size": [w / 100, h / 100], "rooms": [[0.0, 0.0, w / 100, h / 100]], "walls": [],
                    "doors": [], "furniture": furniture, "decor": _decor(rng, furniture, w, h, keep), "start": start, "nest": nest}
            if all(not problems(_at_level(full, level)) for level in range(LEVELS + 1)):
                return full
    raise RuntimeError(f"could not furnish a bedroom for seed {seed}")


def make_home(seed, level):
    """The bedroom for this seed at this level, as a plain dict that json can write."""
    if level not in range(LEVELS + 1):
        raise ValueError(f"level must be 0 to {LEVELS}, got {level}")
    return copy.deepcopy(_at_level(_room(seed), level))


def boxes(home):
    """Walls then furniture, the array BlankRoomEnv uses as env.boxes."""
    return np.array(home["walls"] + [p["rect"] for p in home["furniture"]], dtype=float).reshape(-1, 4)


def train_seed(rng):
    """A training seed that is never an exam or validation seed."""
    return int(rng.integers(FIRST_TRAIN_SEED, 2**31))


def _flood(free, i, j):
    reached = np.zeros_like(free)
    reached[i, j] = True
    while True:
        grown = reached.copy()
        grown[1:] |= reached[:-1]
        grown[:-1] |= reached[1:]
        grown[:, 1:] |= reached[:, :-1]
        grown[:, :-1] |= reached[:, 1:]
        grown &= free
        if (grown == reached).all():
            return reached
        reached = grown


def problems(home, margin=0.2):
    """What is wrong with this home, in plain English. Empty means good."""
    found = []
    need = 2 * E.RADIUS + margin
    solid = boxes(home)
    for n, door in enumerate(home["doors"]):
        if _long_side(door) < need - 1e-9:
            found.append(f"door {n} is {_long_side(door):.2f} m wide and Belfy needs {need:.2f} m")
        if any(_overlap(b, door) for b in solid):
            found.append(f"a box sits in the doorway of door {n}")
    size = tuple(home["size"])
    free = E.free_grid(solid, size)
    axes = E._axes(size)
    i, j = (int(np.argmin(np.abs(axis - c))) for axis, c in zip(axes, home["start"]))
    if not free[i, j]:
        found.append("the start is not free floor")
    else:
        reached = _flood(free, i, j)
        if (free & ~reached).any():
            found.append(f"{int((free & ~reached).sum())} spots of floor are unreachable from the start")
        gx, gy = np.meshgrid(*axes, indexing="ij")
        for n, (x0, y0, x1, y1) in enumerate(home["rooms"]):
            if not (reached & (gx >= x0) & (gx <= x1) & (gy >= y0) & (gy <= y1)).any():
                found.append(f"room {n} has no reachable floor")
    if not E.nest_reachable(home["start"], home["nest"], solid, size):
        found.append("the nest is unreachable from the start")
    return found


def fixtures():
    """Every home Godot and Blender check themselves against."""
    return {"homes": [make_home(s, level) for s in FIXTURE_SEEDS for level in range(LEVELS + 1)]}


if __name__ == "__main__":
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(fixtures(), separators=(",", ":")) + "\n", encoding="utf-8", newline="\n")
    print("wrote", OUT)
