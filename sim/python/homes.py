"""Procedural rooms: one seed gives one layout dict that Python, Godot and Blender all read. Levels 0 to 5 are the bedroom, level 6 is a guest room, level 7 is the bedroom plus a hallway stub."""
import copy
import functools
import json
import math
import pathlib

import numpy as np

import belfy_env as E

BEDROOM = 5
GUEST = 6
HALL = 7
LEVELS = 7
EXAM = range(1000, 1100)
VALID = range(2000, 2200)
FIRST_TRAIN_SEED = 10_000
FIXTURE_SEEDS = (1, 2, 3)
OUT = pathlib.Path(__file__).resolve().parents[1] / "godot" / "fixtures" / "homes.json"
HOLD_HEIGHT = 1.25
MARGIN = 0.10
SOLID_TOP = 0.85
PIECES = (("bed", 1, 1.05, 2.09, 1.00), ("nightstand", 2, 0.40, 0.48, 0.55), ("desk", 2, 1.05, 0.50, 0.75), ("chair", 3, 0.62, 0.60, 1.29),
          ("bookshelf", 3, 0.80, 0.28, 2.02), ("dresser", 4, 1.60, 0.48, 0.78), ("pc_tower", 5, 0.23, 0.45, 0.466),
          ("figure_shelf", 5, 0.40, 0.28, 2.02))
ITEMS = (("books", "bookshelf", 0.229), ("figures", "figure_shelf", 0.24), ("monitor", "desk", 0.496), ("keyboard", "desk", 0.0235),
         ("lamp", "nightstand", 0.50))
DOCK_SIDE, DOCK_FRONT = 50, 120
WALKWAY = 76
DOCK_INSET = 30
HALL_WIDTH, HALL_LENGTH = 95, 200
TUCKED = (frozenset(("chair", "desk")), frozenset(("chair", "pc_tower")))
TALL = ("bookshelf", "figure_shelf")
GUEST_PIECES = tuple((name, GUEST, *rest) for name, _, *rest in PIECES if name in ("bed", "nightstand", "dresser", "bookshelf"))
GUEST_ITEMS = tuple(item for item in ITEMS if item[0] in ("books", "lamp"))
APART = 150
WALL, DOOR = 10, 90
TRIES = 200


def _overlap(a, b):
    return min(a[2], b[2]) - max(a[0], b[0]) > E.TOUCH and min(a[3], b[3]) - max(a[1], b[1]) > E.TOUCH


def _long_side(rect):
    return max(rect[2] - rect[0], rect[3] - rect[1])


def _against(wall, t, a, near, far, w, h):
    return {"S": [t, near, t + a, far], "N": [t, h - far, t + a, h - near], "W": [near, t, far, t + a], "E": [w - far, t, w - near, t + a]}[wall]


def _fits(rect, taken, w, h):
    return rect[0] >= 0 and rect[1] >= 0 and rect[2] <= w and rect[3] <= h and not any(_overlap(rect, r) for r in taken)


def _apart(a, b):
    return math.hypot(max(a[0] - b[2], b[0] - a[2], 0), max(a[1] - b[3], b[1] - a[3], 0))


def _walkable(name, wall, rect, placed, w, h):
    """Touching or at least a walkway away from every side wall and every other piece, except a tucked-in chair."""
    sides = {"W": rect[0], "E": w - rect[2], "S": rect[1], "N": h - rect[3]}
    return (not any(0 < gap < WALKWAY for side, gap in sides.items() if side != wall)
            and not any(0 < _apart(rect, r) < WALKWAY for other, r in placed if frozenset((name, other)) not in TUCKED))


def _keepout(rect, gap):
    return [rect[0] - gap, rect[1] - gap, rect[2] + gap, rect[3] + gap]


def _spots(rng, name, a, made, w, h):
    """Where this piece may go, as (wall, offset along the wall, gap from the wall), in the order to try."""
    if name == "chair":
        desk = made["desk"]
        return [(desk["wall"], desk["t"] + (desk["a"] - a) // 2, desk["d"])]
    if name in ("nightstand", "pc_tower"):
        base = made["bed" if name == "nightstand" else "desk"]
        sides = [base["t"] - a, base["t"] + base["a"]]
        return [(base["wall"], sides[i], 0) for i in rng.permutation(2)]
    walls = [x for x in "NESW" if name != "desk" or x != made["bed"]["wall"]]
    every = [(wall, t, 0) for wall in walls for t in range((w if wall in "NS" else h) - a + 1)]
    return [every[i] for i in rng.permutation(len(every))]


def _furnish(rng, w, h, taken, pieces):
    """Every piece in order, or None if one has no spot. Whatever is in taken stays clear."""
    made, taken, furniture, placed = {}, list(taken), [], []
    for name, level, width, depth, height in pieces:
        a, d = round(width * 100), round(depth * 100)
        for wall, t, near in _spots(rng, name, a, made, w, h):
            rect = _against(wall, t, a, near, near + d if name == "chair" else d, w, h)
            if _fits(rect, taken, w, h) and _walkable(name, wall, rect, placed, w, h):
                placed.append((name, rect))
                made[name] = {"wall": wall, "t": t, "a": a, "d": d}
                taken.append(rect)
                furniture.append({"type": name, "rect": [v / 100 for v in rect], "wall": wall, "level": level, "height": height})
                break
        else:
            return None
    return furniture


def _door(rng, w, h):
    """The doorway the room keeps clear from day one: a 0.9 m spot on the east or north wall, as a cm rect."""
    if rng.integers(2):
        s = int(rng.integers(5, (w - DOOR - 25) // 5 + 1)) * 5
        return [s, h, s + DOOR, h + WALL]
    s = int(rng.integers(5, (h - DOOR - 25) // 5 + 1)) * 5
    return [w, s, w + WALL, s + DOOR]


def _dock(furniture, w, h, keep):
    """The nest spot beside furniture with room to dock: sides and front clear, measured from the dock point, off the door keep-out. None if no spot."""
    rects = [[round(v * 100) for v in p["rect"]] for p in furniture]
    r = DOCK_INSET
    found = []
    for wall in "NESW":
        for t in range(DOCK_SIDE, (w if wall in "NS" else h) - DOCK_SIDE + 1, 5):
            x, y = {"S": (t, r), "N": (t, h - r), "W": (r, t), "E": (w - r, t)}[wall]
            area = _against(wall, t - DOCK_SIDE, 2 * DOCK_SIDE, 0, DOCK_FRONT, w, h)
            if not _inside(keep, (x, y)) and not any(_overlap(area, b) for b in rects):
                found.append((min(_apart(b, (x, y, x, y)) for b in rects), [x / 100, y / 100]))
    return min(found, key=lambda f: f[0])[1] if found else None


def _start(rng, w, h, furniture, nest):
    """A start inset from the walls, far from the nest and clear of every piece, or None."""
    start = [int(rng.integers(50, w - 50 + 1)) / 100, int(rng.integers(50, h - 50 + 1)) / 100]
    clear = all(E.BlankRoomEnv._gap(p["rect"], start) >= E.BOX_CLEARANCE for p in furniture)
    return start if clear and math.dist(start, nest) * 100 >= APART else None


def _poster_at(wall, off, w, h):
    return {"N": [w // 2 + off, h], "S": [w // 2 + off, 0], "E": [w, h // 2 + off], "W": [0, h // 2 + off]}[wall]


def _inside(rect, p):
    return rect[0] <= p[0] <= rect[2] and rect[1] <= p[1] <= rect[3]


def _decor(rng, furniture, w, h, keep, items, levels):
    index = {p["type"]: i for i, p in enumerate(furniture)}
    decor = [{"type": "rug", "level": levels[0], "rect": [w // 5 / 100, h // 5 / 100, (w - w // 5) / 100, (h - h // 5) / 100]}]
    decor += [{"type": t, "level": levels[1], "on": index[on], "height": height} for t, on, height in items]
    free = [x for x in "NESW" if not any(p["wall"] == x and p["type"] in TALL for p in furniture)]
    for i in rng.permutation(len(free))[:2]:
        wall = free[i]
        long = w if wall in "NS" else h
        for span in (range(-50, 51), range(25 - long // 2, long // 2 - 24)):
            offs = [o for o in span if not _inside(keep, _poster_at(wall, o, w, h))]
            if offs:
                break
        decor.append({"type": "poster", "level": levels[1], "wall": wall, "at": [v / 100 for v in _poster_at(wall, offs[int(rng.integers(len(offs)))], w, h)]})
    return decor


def _at_level(full, level):
    keep = {k: [x for x in full[k] if x["level"] <= level] for k in ("furniture", "decor")}
    return {**full, "level": level, **keep}


@functools.lru_cache(maxsize=4096)
def _room(seed, top):
    """The whole room at its top level, with its reserved door as a cm rect: the bedroom (top 5), the guest room (top 6, its own random stream) or the bedroom with its hallway (top 7)."""
    if top == HALL:
        full, door = _room(seed, BEDROOM)
        home = _hall(_at_level(full, HALL), door)
        found = problems(home)
        if found:
            raise RuntimeError(f"the hallway for seed {seed} has problems: {found}")
        return home, door
    guest = top == GUEST
    rng = np.random.default_rng([seed, top] if guest else seed)
    pieces, items, levels = (GUEST_PIECES, GUEST_ITEMS, (top, top)) if guest else (PIECES, ITEMS, (4, 5))
    for _ in range(TRIES):
        w, h = int(rng.integers(70, 101)) * 5, int(rng.integers(70, 91)) * 5
        door = _door(rng, w, h)
        keep = _keepout(door, 30)
        furniture = _furnish(rng, w, h, [keep], pieces)
        nest = furniture and _dock(furniture, w, h, keep)
        start = nest and _start(rng, w, h, furniture, nest)
        if start:
            full = {"seed": seed, "level": top, "size": [w / 100, h / 100], "rooms": [[0.0, 0.0, w / 100, h / 100]], "walls": [],
                    "doors": [], "furniture": furniture, "decor": _decor(rng, furniture, w, h, keep, items, levels), "start": start, "nest": nest}
            if all(not problems(_at_level(full, level)) for level in ([top] if guest else range(top + 1))):
                return full, door
    raise RuntimeError(f"could not furnish a room for seed {seed}")


def _hall(home, door):
    """The bedroom plus a hallway stub (2 m long is a design choice) along its door's wall, just outside the band, start at the far end, no random numbers."""
    w, h = (round(v * 100) for v in home["size"])
    north = door[1] == h
    length, depth = (w, h) if north else (h, w)
    a, b = (door[0], door[2]) if north else (door[1], door[3])
    lo = min(max((a + b - HALL_LENGTH) / 2, 0), length - HALL_LENGTH)
    near = depth + WALL
    end = near + HALL_WIDTH

    def put(rect):
        return [v / 100 for v in (rect if north else [rect[1], rect[0], rect[3], rect[2]])]

    walls = [[0, depth, a, near], [b, depth, length, near], [0, near, lo, end], [lo + HALL_LENGTH, near, length, end]]
    starts = [put([u, near + HALL_WIDTH / 2] * 2)[:2] for u in (lo + 50, lo + HALL_LENGTH - 50)]
    return {**home, "level": HALL, "size": put([0, 0, length, end])[2:], "rooms": [home["rooms"][0], put([lo, near, lo + HALL_LENGTH, end])],
            "doors": [[v / 100 for v in door]], "walls": [put(r) for r in walls if r[2] > r[0] and r[3] > r[1]],
            "start": max(starts, key=lambda p: math.dist(p, home["nest"]))}


def make_home(seed, level):
    """The room for this seed at this level (bedroom 0 to 5, guest room 6, bedroom plus hallway 7), as a plain dict that json can write."""
    if level not in range(LEVELS + 1):
        raise ValueError(f"level must be 0 to {LEVELS}, got {level}")
    full = _room(seed, level if level in (GUEST, HALL) else BEDROOM)[0]
    return copy.deepcopy(_at_level(full, level))


def boxes(home):
    """Walls then the solid furniture (top above SOLID_TOP, with what sits on it), the array BlankRoomEnv uses as env.boxes."""
    lift = {}
    for d in home["decor"]:
        if "on" in d:
            lift[d["on"]] = max(lift.get(d["on"], 0), d["height"])
    solid = [p["rect"] for i, p in enumerate(home["furniture"]) if p["height"] + lift.get(i, 0) > SOLID_TOP]
    return np.array(home["walls"] + solid, dtype=float).reshape(-1, 4)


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
    return {"hold_height": HOLD_HEIGHT, "homes": [make_home(s, level) for s in FIXTURE_SEEDS for level in range(LEVELS + 1)]}


if __name__ == "__main__":
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(fixtures(), separators=(",", ":")) + "\n", encoding="utf-8", newline="\n")
    print("wrote", OUT)
