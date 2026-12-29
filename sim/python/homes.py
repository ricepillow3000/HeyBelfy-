"""Procedural rooms: one seed gives one layout dict that Python, Godot and Blender all read. Levels 0 to 5 are the bedroom, level 6 is a guest room, level 7 is the bedroom plus a hallway stub, level 8 adds a guest room across the hallway, level 9 adds a third bedroom at the end of a longer hallway, level 10 is the bedroom at the end of a long hallway with 4 to 10 more rooms off both sides, level 11 is that house with a living room, a kitchen, a dining room, a bathroom and other real rooms (kinds names them, in the order of rooms)."""
import copy
import functools
import json
import math
import operator
import pathlib

import numpy as np

import belfy_env as E

BEDROOM = 5
GUEST = 6
HALL = 7
BOTH = 8
THIRD = 9
WING = 10
LEVELS = 10
HOUSEHOLD = 11
MORE_ROOMS = (4, 10)
EXAM = range(1000, 1100)
VALID = range(2000, 2200)
FIRST_TRAIN_SEED = 10_000
FIXTURE_SEEDS = (1, 2, 3)
OUT = pathlib.Path(__file__).resolve().parents[1] / "godot" / "fixtures" / "homes.json"
HOLD_HEIGHT = 1.25
MARGIN = 0.10
SOLID_TOP = 0.85
SOLID_UNDER = 1.65
PIECES = (("bed", 1, 1.05, 2.09, 1.00, 0, "wall", None, 0), ("nightstand", 2, 0.40, 0.48, 0.55, 0, "beside", "bed", 0),
          ("desk", 2, 1.05, 0.50, 0.75, 0, "away", "bed", 0), ("chair", 3, 0.62, 0.60, 1.29, 0, "front", "desk", 0),
          ("bookshelf", 3, 0.80, 0.28, 2.02, 0, "wall", None, 0), ("dresser", 4, 1.60, 0.48, 0.78, 0, "wall", None, 0),
          ("pc_tower", 5, 0.23, 0.45, 0.466, 0, "beside", "desk", 0), ("figure_shelf", 5, 0.40, 0.28, 2.02, 0, "wall", None, 0))
ITEMS = (("books", "bookshelf", 0.229), ("figures", "figure_shelf", 0.24), ("monitor", "desk", 0.496), ("keyboard", "desk", 0.0235),
         ("lamp", "nightstand", 0.50))
DOCK_SIDE, DOCK_FRONT = 50, 120
WALKWAY = 76
DOCK_INSET = 30
HALL_WIDTH, HALL_LENGTH = 95, 200
TALL = ("bookshelf", "figure_shelf")
SIZES = {name: (*size, False) for name, _, *size, _, _, _ in PIECES} | {
    "sofa": (2.18, 0.88, 0.88, 0, True), "armchair": (0.819, 0.959, 1.010, 0, True), "coffee_table": (0.90, 0.55, 0.45, 0, False),
    "side_table": (0.55, 0.55, 0.45, 0, False), "floor_lamp": (0.35, 0.35, 1.60, 0, False), "tv_stand": (1.80, 0.42, 0.39, 0, False),
    "tv": (1.23, 0.08, 0.72, 0.39, False), "fish_tank": (1.22, 0.46, 1.28, 0, False), "house_plant": (0.50, 0.50, 1.50, 0, True),
    "kitchen_counter": (1.80, 0.64, 0.91, 0, False), "wall_cabinet": (1.80, 0.33, 0.76, 1.37, False), "fridge": (0.91, 0.74, 1.78, 0, False),
    "stove": (0.76, 0.66, 0.91, 0, False), "range_hood": (0.76, 0.50, 0.60, 1.60, False), "kitchen_island": (1.20, 0.75, 0.91, 0, False),
    "bar_stool": (0.40, 0.40, 0.65, 0, False), "dining_table": (1.40, 0.80, 0.74, 0, False), "dining_chair": (0.45, 0.51, 0.95, 0, False),
    "hanging_lamp": (0.45, 0.45, 0.30, 1.49, False), "sideboard": (1.60, 0.40, 0.90, 0, False), "toilet": (0.447, 0.749, 0.781, 0, False),
    "vanity": (0.635, 0.552, 0.886, 0, False), "shower": (1.524, 0.914, 1.956, 0, False), "bathtub": (1.524, 0.768, 0.368, 0, False),
    "towel_rail": (0.654, 0.076, 0.060, 1.189, False), "washing_machine": (0.69, 0.80, 0.98, 0, False), "drying_rack": (1.73, 0.57, 1.03, 0, False),
    "coat_stand": (0.50, 0.50, 1.75, 0, True), "standing_mirror": (0.78, 0.06, 1.96, 0, False), "twin_bed": (1.12, 1.99, 1.00, 0, True),
    "wardrobe": (0.78, 0.50, 1.90, 0, False), "toy_storage": (0.99, 0.44, 0.56, 0, False)}
SOFT = ("bed", *(name for name, size in SIZES.items() if size[-1]))
ROOMS = {
    "living_room": ((80, 100), 4, (("sofa", "wall", None, 0), ("coffee_table", "front", "sofa", 45), ("tv_stand", "opposite", "sofa", 0), ("tv", "over", "tv_stand", 0),
                                   ("floor_lamp", "beside", "sofa", 0), ("side_table", "beside", "sofa", 0), ("armchair", "around", "coffee_table", 30),
                                   ("bookshelf", "wall", None, 0), ("fish_tank", "wall", None, 0), ("house_plant", "corner", None, 0))),
    "kitchen": ((70, 90), 5, (("fridge", "corner", None, 0), ("kitchen_counter", "beside", "fridge", 0), ("wall_cabinet", "over", "kitchen_counter", 0),
                              ("stove", "beside", "kitchen_counter", 0), ("range_hood", "over", "stove", 0), ("kitchen_island", "middle", None, 40),
                              ("bar_stool", "around", "kitchen_island", 0), ("bar_stool", "around", "kitchen_island", 0))),
    "dining_room": ((70, 90), 6, (("dining_table", "middle", None, 51), *[("dining_chair", "around", "dining_table", 0)] * 4, ("hanging_lamp", "over", "dining_table", 0),
                                  ("sideboard", "wall", None, 0), ("house_plant", "corner", None, 0))),
    "bathroom": ((50, 70), 3, (("shower", "corner", None, 0), ("toilet", "wall", None, 0), ("vanity", "wall", None, 0), ("bathtub", "corner", None, 0),
                               ("towel_rail", "wall", None, 0))),
    "laundry": ((50, 70), 2, (("washing_machine", "corner", None, 0), ("drying_rack", "wall", None, 0), ("coat_stand", "corner", None, 0))),
    "office": ((60, 80), 3, (("desk", "wall", None, 0), ("chair", "front", "desk", 0), ("bookshelf", "wall", None, 0), ("coat_stand", "corner", None, 0),
                             ("house_plant", "corner", None, 0))),
    "kids_room": ((70, 90), 3, (("twin_bed", "wall", None, 0), ("nightstand", "beside", "twin_bed", 0), ("wardrobe", "wall", None, 0), ("toy_storage", "wall", None, 0),
                                ("standing_mirror", "wall", None, 0))),
}
EVERY_HOME = ("living_room", "kitchen", "dining_room", "bathroom")
SOME_HOMES = ("bathroom", "laundry", "office", "kids_room", "kids_room")
NOTCH = 30
GUEST_PIECES = tuple((name, GUEST, *rest) for name, _, *rest in PIECES if name in ("bed", "nightstand", "dresser", "bookshelf"))
GUEST_ITEMS = tuple(item for item in ITEMS if item[0] in ("books", "lamp"))
APART = 150
WALL, DOOR = 10, 90
EXTRA = (100, 300)
TRIES = 200
MIN_DETOUR = 1.05
NORMAL = {"S": (0, -1), "N": (0, 1), "W": (-1, 0), "E": (1, 0)}
ACROSS = {"S": "N", "N": "S", "W": "E", "E": "W"}


def _overlap(a, b):
    return a[2] - b[0] > E.TOUCH and b[2] - a[0] > E.TOUCH and a[3] - b[1] > E.TOUCH and b[3] - a[1] > E.TOUCH and min(a[2] - a[0], a[3] - a[1], b[2] - b[0], b[3] - b[1]) > E.TOUCH


def _long_side(rect):
    return max(rect[2] - rect[0], rect[3] - rect[1])


def _against(wall, t, a, near, far, w, h):
    return {"S": [t, near, t + a, far], "N": [t, h - far, t + a, h - near], "W": [near, t, far, t + a], "E": [w - far, t, w - near, t + a]}[wall]


def _fits(rect, taken, w, h):
    return rect[0] >= 0 and rect[1] >= 0 and rect[2] <= w and rect[3] <= h and not any(_overlap(rect, r) for r in taken)


def _apart(a, b):
    return math.hypot(max(a[0] - b[2], b[0] - a[2], 0), max(a[1] - b[3], b[1] - a[3], 0))


def _walkable(wall, rect, others, w, h, notch):
    """At most a notch away, or at least a walkway away, from every side wall and every other piece."""
    sides = {"W": rect[0], "E": w - rect[2], "S": rect[1], "N": h - rect[3]}
    return not any(notch < gap < WALKWAY for gap in [*(gap for side, gap in sides.items() if side != wall), *(_apart(rect, r) for r in others)])


def _keepout(rect, gap):
    return [rect[0] - gap, rect[1] - gap, rect[2] + gap, rect[3] + gap]


def _around(base, gap, a, d, w, h):
    """The seats round a piece, a gap off it, their backs away from it: sides that seat two first, then the ends, then the rest."""
    x0, y0, x1, y1 = base["rect"]
    seats = []
    for wall, room in (("S", y0), ("N", h - y1), ("W", x0), ("E", w - x1)):
        lo, hi = (x0, x1) if wall in "NS" else (y0, y1)
        n = max(1, (hi - lo) // (3 * a // 2))
        seats += [(-n, wall in (base["wall"], ACROSS[base["wall"]]), (wall, lo + (hi - lo) * (2 * i + 1) // (2 * n) - a // 2, room - gap - d)) for i in range(n)]
    return [spot for *_, spot in sorted(seats, key=lambda s: s[:2])]


def _spots(rng, how, base, gap, a, d, w, h):
    """Where this piece may go, as (wall, offset along the wall, gap from the wall), in the order to try. base is the piece it belongs to, if any."""
    if how == "around":
        return _around(base, gap, a, d, w, h)
    if how == "beside":
        sides = [base["t"] - a - gap, base["t"] + base["a"] + gap]
        return [(base["wall"], sides[i], base["near"]) for i in rng.permutation(2)]
    middle = base and base["t"] + (base["a"] - a) // 2
    if how == "front":
        return [(base["wall"], middle, base["near"] + base["d"] + gap)]
    if how == "over":
        return [(base["wall"], middle, base["near"] and base["near"] + (base["d"] - d) // 2)]
    walls = [ACROSS[base["wall"]]] if how == "opposite" else [x for x in "NESW" if how != "away" or x != base["wall"]]
    every = []
    for wall in walls:
        long, deep = (w, h) if wall in "NS" else (h, w)
        off = gap + WALKWAY
        every += ([(wall, t, near) for t in range(off, long - a - off + 1, 5) for near in range(off, deep - d - off + 1, 5)] if how == "middle"
                  else [(wall, t, 0) for t in ((0, long - a) if how == "corner" else range(long - a + 1))])
    return sorted(every, key=lambda s: abs(s[1] - middle)) if how == "opposite" else (every[i] for i in rng.permutation(len(every)).tolist())


def _furnish(rng, w, h, taken, pieces, must=None, notch=0):
    """Every piece in order, or None if one of the first must (all of them, when must is None) has no spot. Whatever is in taken stays clear. A piece that hangs only has to miss what is as high as it is. wall is the side a piece has its back to; a desk chair and a coffee table take the wall of the desk or sofa they face."""
    made, furniture = {}, []
    for n, (name, level, width, depth, height, under, how, host, gap) in enumerate(pieces):
        a, d, base = round(width * 100), round(depth * 100), made.get(host)
        group = base["group"] if base and how not in ("away", "opposite") else n
        placed = [p["rect"] for p in made.values() if p["under"] < under + height and under < p["top"]]
        others = [p["rect"] for p in made.values() if p["group"] != group]
        for wall, t, near in _spots(rng, how, base, gap, a, d, w, h) if base or not host else ():
            rect = _against(wall, t, a, near, near + d, w, h)
            if _fits(rect, [*taken, *placed], w, h) and (under or _walkable(wall, rect, others, w, h, notch)):
                made[name if name not in made else n] = {"wall": wall, "t": t, "a": a, "d": d, "near": near, "rect": rect, "group": group, "under": under, "top": under + height}
                furniture.append({"type": name, "rect": [v / 100 for v in rect], "wall": wall, "level": level, "height": round(under + height, 3), **({"underside": under} if under else {})})
                break
        else:
            if must is None or n < must:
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
    """A start inset from the walls, far from the nest (when there is one) and clear of every piece, or None."""
    start = [int(rng.integers(50, w - 50 + 1)) / 100, int(rng.integers(50, h - 50 + 1)) / 100]
    clear = all(E.BlankRoomEnv._gap(p["rect"], start) >= E.BOX_CLEARANCE for p in furniture)
    return start if clear and (nest is None or math.dist(start, nest) * 100 >= APART) else None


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


def _drawn(rng, seed, top, check=True):
    """Furnished rooms from this stream, one after another, as (room, its reserved door as a cm rect): the bedroom (top 5) or a guest room (top 6, 8 or 9). Each has passed problems(), unless check is False."""
    guest = top in (GUEST, BOTH, THIRD, WING)
    pieces, items, levels = (tuple((name, top, *rest) for name, _, *rest in GUEST_PIECES), GUEST_ITEMS, (top, top)) if guest else (PIECES, ITEMS, (4, 5))
    for _ in range(5 * TRIES):
        w, h = int(rng.integers(70, 101)) * 5, int(rng.integers(70, 91)) * 5
        door = _door(rng, w, h)
        keep = _keepout(door, 30)
        furniture = _furnish(rng, w, h, [keep], pieces)
        nest = furniture and _dock(furniture, w, h, keep)
        start = nest and _start(rng, w, h, furniture, nest)
        if start:
            full = {"seed": seed, "level": top, "size": [w / 100, h / 100], "rooms": [[0.0, 0.0, w / 100, h / 100]], "walls": [],
                    "doors": [], "furniture": furniture, "decor": _decor(rng, furniture, w, h, keep, items, levels), "start": start, "nest": nest}
            if not check or all(not problems(_at_level(full, level)) for level in ([top] if guest else range(top + 1))):
                yield full, door


@functools.lru_cache(maxsize=4096)
def _room(seed, top):
    """The whole room at its top level, with its reserved door as a cm rect: the bedroom (top 5), the guest room (top 6, its own random stream), the bedroom with its hallway (top 7) or that plus a guest room across the hallway (top 8, the guest's own door as drawn) or that plus a third bedroom down a longer hallway (top 9)."""
    if top == HALL:
        full, door = _room(seed, BEDROOM)
        home = _hall(_at_level(full, HALL), door)
        found = problems(home)
        if found:
            raise RuntimeError(f"the hallway for seed {seed} has problems: {found}")
        return home, door
    if top == BOTH:
        return _across(seed)
    if top == THIRD:
        return _third(seed)
    if top in (WING, HOUSEHOLD):
        return _wing(seed, top)
    made = next(_drawn(np.random.default_rng([seed, top] if top == GUEST else seed), seed, top), None)
    if made is None:
        raise RuntimeError(f"could not furnish a room for seed {seed}")
    return made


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


def _flat(rect):
    return rect[2] - rect[0] > rect[3] - rect[1]


def _cm(values):
    return [round(v * 100, 6) for v in values]


def _after(m, n):
    """The move that does n first, then m. A move is (a, b, c, d, x, y): x' = a*x + b*y + x_shift, y' = c*x + d*y + y_shift, shifts in cm."""
    return (m[0] * n[0] + m[1] * n[2], m[0] * n[1] + m[1] * n[3], m[2] * n[0] + m[3] * n[2], m[2] * n[1] + m[3] * n[3],
            m[0] * n[4] + m[1] * n[5] + m[4], m[2] * n[4] + m[3] * n[5] + m[5])


def _move(m, v):
    """A rect, or a point, in meters moved by m, back in meters."""
    x0, y0, x1, y1 = _cm(v * 2 if len(v) == 2 else v)
    (a, b), (c, d) = ([m[0] * x + m[1] * y + m[4], m[2] * x + m[3] * y + m[5]] for x, y in ((x0, y0), (x1, y1)))
    moved = [min(a, c) / 100, min(b, d) / 100, max(a, c) / 100, max(b, d) / 100]
    return moved[:2] if len(v) == 2 else moved


def _face(m, wall):
    """The wall letter this wall gets once m has moved the room."""
    x, y = NORMAL[wall]
    return next(k for k, n in NORMAL.items() if n == (m[0] * x + m[1] * y, m[2] * x + m[3] * y))


def template(home):
    """Which side of her heading, as she leaves the last door (level 8: the guest door, level 9: the third bedroom's door), the bedroom door's middle lies on: R, L, or S when the middles line up. At level 8 the doors overlap along the hallway, so her shortest path may still run nearly straight; at level 9 the bedroom door is in the hallway's side wall, so it is never S. Works on the 5 cm grid in the world frame."""
    door, bedroom, room = ([round(v * 100) for v in r] for r in (home["doors"][-1], home["doors"][0], home["rooms"][-1]))
    k = 0 if door[2] - door[0] < door[3] - door[1] else 1
    heading = 1 if door[k] + door[k + 2] > room[k] + room[k + 2] else -1
    dx, dy = (bedroom[i] + bedroom[i + 2] - door[i] - door[i + 2] for i in (0, 1))
    c = heading * dy if k == 0 else -heading * dx
    return "R" if c < 0 else "L" if c > 0 else "S"


def _line(door):
    """The points every 5 cm along a door's gap, on its centre line."""
    i = 0 if _flat(door) else 1
    steps = np.arange(door[i], door[i + 2] + 1, 5)
    points = np.stack([steps, np.full(len(steps), (door[1 - i] + door[3 - i]) / 2)], axis=1)
    return points if i == 0 else points[:, ::-1]


def _matters(start, nest, doors):
    """True if, ignoring furniture, the shortest walk from start through each door's gap (its centre line, a point every 5 cm) in order to the nest is at least MIN_DETOUR times the straight line. Everything is hall-frame cm."""
    a, b = map(_line, doors)
    walk = np.hypot(*(a - start).T)[:, None] + np.hypot(*(a[:, None] - b[None]).transpose(2, 0, 1)) + np.hypot(*(b - nest).T)[None]
    return walk.min() >= MIN_DETOUR * math.dist(start, nest)


def _turns(rng, full, raw):
    """The two ways to turn a drawn room so its door faces south, the plain turn and its mirror, in a random order."""
    gw, gh = (round(v * 100) for v in full["size"])
    north = _flat(raw)
    turn = (1, 0, 0, -1, 0, gh) if north else (0, 1, -1, 0, 0, gw)
    turns = [turn, _after((-1, 0, 0, 1, gw if north else gh, 0), turn)]
    return turns[::-1] if rng.integers(2) else turns


def _moved(full, move, n):
    """A room's furniture and decor moved by move, with each decor item's furniture number pushed up by n."""
    decor = []
    for d in full["decor"]:
        if "rect" in d:
            d = {**d, "rect": _move(move, d["rect"])}
        if "on" in d:
            d = {**d, "on": d["on"] + n}
        if "at" in d:
            d = {**d, "at": _move(move, d["at"]), "wall": _face(move, d["wall"])}
        decor.append(d)
    return [{**p, "rect": _move(move, p["rect"]), "wall": _face(move, p["wall"])} for p in full["furniture"]], decor


def _minus(a, b):
    """The rect a with the rect b cut out of it, as up to four rects."""
    x0, y0, x1, y1 = max(a[0], b[0]), max(a[1], b[1]), min(a[2], b[2]), min(a[3], b[3])
    if x0 >= x1 or y0 >= y1:
        return [a]
    return [r for r in ([a[0], a[1], a[2], y0], [a[0], y1, a[2], a[3]], [a[0], y0, x0, y1], [x1, y0, a[2], y1]) if r[2] > r[0] and r[3] > r[1]]


def _across(seed):
    """Level 7 plus a guest room across the hallway: built like level 6 from its own stream, turned so its door faces the hallway (and maybe mirrored to fit), set behind a new wall band with its door cut in it, with a start drawn here that makes the doors matter. The first draw that passes problems() wins. Gives (home, the guest's door as drawn)."""
    home, door = _room(seed, HALL)
    out = (1, 0, 0, 1, 0, 0) if _flat(door) else (0, 1, 1, 0, 0, 0)
    length, end = _cm(_move(out, home["size"]))
    stub = _cm(_move(out, home["rooms"][1]))
    bedroom = _cm(_move(out, home["doors"][0]))
    nest = _cm(_move(out, home["nest"]))
    rng = np.random.default_rng([seed, BOTH])
    want = "R" if seed in EXAM else "L"
    sign = 1 if _flat(door) else -1

    def seats(full, raw):
        gw, gh = (round(v * 100) for v in full["size"])
        for turn in _turns(rng, full, raw):
            gate = _cm(_move(turn, [v / 100 for v in raw]))[::2]
            opts = [o for o in range(0, int(length) + 1, 5) if stub[0] <= o + gate[0] and o + gate[1] <= stub[2] and (sign * (bedroom[0] - o - gate[0]) < 0) == (want == "R")]
            for o in (opts[i] for i in rng.permutation(len(opts))):
                move = _after((1, 0, 0, 1, o, end + WALL), turn)
                for _ in range(TRIES):
                    start = _start(rng, gw, gh, full["furniture"], None)
                    if start and _matters(np.array(_cm(_move(move, start))), nest, [[o + gate[0], end, o + gate[1], end + WALL], bedroom]):
                        yield move, gate, start
                        break

    for full, raw in _drawn(rng, seed, BOTH, False):
        for hall, gate, start in seats(full, raw):
            room = _cm(_move(hall, full["rooms"][0]))
            move = _after(out, hall)
            furniture, decor = _moved(full, move, len(home["furniture"]))
            total, top = max(length, room[2]), room[3]
            bands = [[0, end, room[0] + gate[0], end + WALL], [room[0] + gate[1], end, total, end + WALL], [0, end + WALL, room[0], top], [room[2], end + WALL, total, top], [length, 0, total, end]]
            made = {**home, "level": BOTH, "size": _move(out, [total / 100, top / 100]), "rooms": [*home["rooms"], _move(move, full["rooms"][0])],
                    "doors": [*home["doors"], _move(move, [v / 100 for v in raw])],
                    "walls": [*home["walls"], *(_move(out, [v / 100 for v in r]) for r in bands if r[2] > r[0] and r[3] > r[1])],
                    "furniture": [*home["furniture"], *furniture],
                    "decor": [*home["decor"], *decor], "start": _move(move, start)}
            if not problems(made):
                return made, raw
    raise RuntimeError(f"could not set a guest room across the hallway for seed {seed}")


def _third(seed):
    """Level 8 plus a third bedroom at the end of a longer hallway, built like level 6 from its own stream. The hallway grows out of the end of the stub that puts the bedroom door on the side the template wants (exam right, the rest left), ends EXTRA past the old box (1 m, a bit more than a door gap, to 3 m, under the 3.5 m shortest room side so it stays a hallway) and closes with a new wall band and the room turned to face it. If it grows toward zero, all of level 8 slides by one shift. The start is drawn in the third room and the walk through the third door then the bedroom door must matter; the guest door is left out because the guest room is a dead end off the hallway that the shortest walk never enters. Gives (home, the third room's door as drawn)."""
    home = _room(seed, BOTH)[0]
    flat = _flat(home["doors"][0])
    out = (1, 0, 0, 1, 0, 0) if flat else (0, 1, 1, 0, 0, 0)
    total, top = _cm(_move(out, home["size"]))
    stub = _cm(_move(out, home["rooms"][1]))
    bedroom = _cm(_move(out, home["doors"][0]))
    nest = _cm(_move(out, home["nest"]))
    d = 1 if (seed in EXAM) != flat else -1
    rng = np.random.default_rng([seed, THIRD])

    def seats(full, raw, tip):
        gw, gh = (round(v * 100) for v in full["size"])
        for turn in _turns(rng, full, raw):
            gate = _cm(_move(turn, [v / 100 for v in raw]))[::2]
            for gap in rng.permutation(np.arange(stub[1], stub[3] - DOOR + 1, 5)).tolist():
                if gap < gate[0]:
                    continue
                hall = _after((0, d, 1, 0, tip + d * WALL, gap - gate[0]), turn)
                door = [min(tip, tip + d * WALL), gap, max(tip, tip + d * WALL), gap + DOOR]
                for _ in range(TRIES):
                    start = _start(rng, gw, gh, full["furniture"], None)
                    if start and _matters(np.array(_cm(_move(hall, start))), nest, [door, bedroom]):
                        yield hall, door, start
                        break

    def build(full, tip, hall, door, start):
        room = _cm(_move(hall, full["rooms"][0]))
        sh = max(0, -room[0])
        lift = _after(out, (1, 0, 0, 1, sh, 0))
        shift = (1, 0, 0, 1, sh, 0) if flat else (1, 0, 0, 1, 0, sh)
        ext = [stub[2], stub[1], tip, stub[3]] if d > 0 else [tip, stub[1], stub[0], stub[3]]
        fresh = [[min(0, room[0]), 0, max(total, room[2]), max(top, room[3])]]
        for cut in ([0, 0, total, top], ext, door, room):
            fresh = [r for piece in fresh for r in _minus(piece, cut)]
        walls = [r for w in home["walls"] for r in _minus(_cm(_move(out, w)), ext)] + fresh
        old_furniture, old_decor = _moved(home, shift, 0)
        furniture, decor = _moved(full, _after(lift, hall), len(old_furniture))
        return {**home, "level": THIRD, "size": _move(lift, [max(total, room[2]) / 100, max(top, room[3]) / 100]),
                "rooms": [*(_move(shift, r) for r in home["rooms"]), *(_move(lift, [v / 100 for v in r]) for r in (ext, room))],
                "doors": [*(_move(shift, r) for r in home["doors"]), _move(lift, [v / 100 for v in door])],
                "walls": [_move(lift, [v / 100 for v in r]) for r in walls], "furniture": [*old_furniture, *furniture], "decor": [*old_decor, *decor],
                "start": _move(_after(lift, hall), start), "nest": _move(shift, home["nest"])}

    for full, raw in _drawn(rng, seed, THIRD, False):
        extra = int(rng.integers(EXTRA[0] // 5, EXTRA[1] // 5 + 1)) * 5
        tip = total + extra if d > 0 else -extra
        for hall, door, start in seats(full, raw, tip):
            made = build(full, tip, hall, door, start)
            if not problems(made):
                return made, raw
    raise RuntimeError(f"could not set a third bedroom at the end of a longer hallway for seed {seed}")


def _kind_room(rng, seed, kind):
    """A furnished room of this kind, with its door as a cm rect. A door's width of floor inside the door stays clear, and she can get from there to all the open floor."""
    (small, big), must, rules = ROOMS[kind]
    pieces = [(name, HOUSEHOLD, *SIZES[name][:4], how, host, gap) for name, how, host, gap in rules]
    for _ in range(TRIES * TRIES):
        w, h = (int(v) * 5 for v in rng.integers(small, big + 1, 2))
        door = _door(rng, w, h)
        clear = [door[0], h - DOOR, door[2], door[3]] if _flat(door) else [w - DOOR, door[1], door[2], door[3]]
        furniture = _furnish(rng, w, h, [clear], pieces, must, NOTCH)
        if furniture:
            index = {p["type"]: i for i, p in enumerate(furniture)}
            inside = [(clear[0] + min(clear[2], w)) / 200, (clear[1] + min(clear[3], h)) / 200]
            room = {"seed": seed, "kind": kind, "size": [w / 100, h / 100], "rooms": [[0.0, 0.0, w / 100, h / 100]], "walls": [], "doors": [], "furniture": furniture,
                    "decor": [{"type": t, "level": HOUSEHOLD, "on": index[on], "height": height} for t, on, height in ITEMS if on in index], "start": inside, "nest": inside}
            if not problems(room):
                return room, door
    raise RuntimeError(f"could not furnish a {kind} for seed {seed}")


def _kinds(rng):
    """The rooms off one home's hallway besides her bedroom, in the order they are set down: the four every home has, plus none to all of the rest."""
    kinds = [*EVERY_HOME, *(SOME_HOMES[i] for i in rng.permutation(len(SOME_HOMES))[:int(rng.integers(len(SOME_HOMES) + 1))])]
    return [kinds[i] for i in rng.permutation(len(kinds))]


def _wing(seed, level):
    """The bedroom at the west end of a long east-west hallway, with MORE_ROOMS more rooms built like level 6 (level 11: real kinds of rooms, named in kinds) from its own stream, each turned to face the hallway, its door cut in the wall band between them. Each room goes on the side that is shorter so far, so the house stays a rectangle. Everything else in the box is wall. The start is drawn in the room whose door is farthest down the hallway, and the walk through its door then the bedroom door must matter. The first draw that passes problems() wins. Gives (home, the bedroom's door as drawn)."""
    bed, bed_raw = _room(seed, BEDROOM)
    rng = np.random.default_rng([seed, level])
    drawn = _drawn(rng, seed, WING, False)
    for _ in range(TRIES):
        rooms = [(bed, bed_raw), *((next(drawn) for _ in range(int(rng.integers(MORE_ROOMS[0], MORE_ROOMS[1] + 1)))) if level == WING
                                   else (_kind_room(rng, seed, kind) for kind in _kinds(rng)))]
        sides, ends, placed = ([], []), [0, 0], []
        for full, raw in rooms:
            turn = _turns(rng, full, raw)[0]
            box = _cm(_move(turn, full["rooms"][0]))
            k = 0 if not placed else int(ends[1] < ends[0])
            sides[k].append((full, raw, turn, ends[k], box))
            placed.append(k)
            ends[k] += box[2] + WALL
        low = max(b[3] for *_, b in sides[0]) + WALL
        high = low + HALL_WIDTH
        length = max(ends) - WALL
        top = high + WALL + max((b[3] for *_, b in sides[1]), default=0)
        made, n, pieces = [], 0, {"furniture": [], "decor": []}
        for k, side in enumerate(sides):
            for full, raw, turn, o, _ in side:
                move = _after((1, 0, 0, -1, o, low - WALL) if k == 0 else (1, 0, 0, 1, o, high + WALL), turn)
                furniture, decor = _moved(full, move, n)
                n += len(furniture)
                pieces["furniture"] += furniture
                pieces["decor"] += decor
                made.append((full, move, _cm(_move(move, full["rooms"][0])), _cm(_move(move, [v / 100 for v in raw]))))
        hall = [0, low, length, high]
        fresh = [[0, 0, length, top]]
        for cut in [hall, *(r for *_, room, door in made for r in (room, door))]:
            fresh = [r for piece in fresh for r in _minus(piece, cut)]
        nest = _cm(_move(made[0][1], bed["nest"]))
        full, move, room, door = max(made[1:], key=lambda m: m[3][0])
        gw, gh = (round(v * 100) for v in full["size"])
        for _ in range(TRIES):
            start = _start(rng, gw, gh, full["furniture"], None)
            if start and _matters(np.array(_cm(_move(move, start))), nest, [door, made[0][3]]):
                break
        else:
            continue
        home = {**bed, "level": level, "size": [length / 100, top / 100], "rooms": [made[0][2], hall, *(m[2] for m in made[1:])],
                "doors": [m[3] for m in made], "walls": fresh, **pieces, "start": _move(move, start), "nest": [v / 100 for v in nest]}
        home = {**home, **{k: [[v / 100 for v in r] for r in home[k]] for k in ("rooms", "doors", "walls")}}
        if level == HOUSEHOLD:
            home["kinds"] = ["bedroom", "hallway", *(m[0]["kind"] for m in made[1:])]
        if not problems(home):
            return home, bed_raw
    raise RuntimeError(f"could not line a long hallway with rooms for seed {seed}")


def make_home(seed, level):
    """The room for this seed at this level (bedroom 0 to 5, guest room 6, bedroom plus hallway 7, plus a guest room across it 8, plus a third bedroom down a longer hallway 9, the bedroom at the end of a long hallway lined with rooms 10, that with a living room, a kitchen and other real rooms 11), as a plain dict that json can write."""
    if level not in range(HOUSEHOLD + 1):
        raise ValueError(f"level must be 0 to {HOUSEHOLD}, got {level}")
    full = _room(operator.index(seed), max(level, BEDROOM))[0]
    return copy.deepcopy(_at_level(full, level))


def solid(home):
    """One bool per piece: its top, with the tallest item on it, is above SOLID_TOP, and its underside, if it hangs, is below SOLID_UNDER. The real apartments, level 0, keep every tall piece solid, as their saved flights were flown."""
    lift = {}
    for d in home["decor"]:
        if "on" in d:
            lift[d["on"]] = max(lift.get(d["on"], 0), d["height"])
    return [p["height"] + lift.get(i, 0) > SOLID_TOP and (p.get("level") == 0 or p.get("underside", 0) < SOLID_UNDER) for i, p in enumerate(home["furniture"])]


def boxes(home):
    """Walls, then the solid furniture, then any people: the array BlankRoomEnv uses as env.boxes."""
    return np.array(home["walls"] + [p["rect"] for p, s in zip(home["furniture"], solid(home)) if s] + [p["rect"] for p in home.get("people", [])], dtype=float).reshape(-1, 4)


def soft(home):
    """One bool per box in boxes(home): True where a touch feels soft. Walls, hard furniture and people are hard, beds, sofas, armchairs, plants and coats are soft."""
    return [False] * len(home["walls"]) + [p["type"] in (SOFT if p.get("level") == HOUSEHOLD else ("bed",)) for p, s in zip(home["furniture"], solid(home)) if s] + [False] * len(home.get("people", []))


def train_seed(rng):
    """A training seed that is never an exam or validation seed."""
    return int(rng.integers(FIRST_TRAIN_SEED, 2**31))


def _runs(free):
    """A number for every cell, the same along each unbroken stretch of free floor in a row."""
    walls = np.pad(~free, ((0, 0), (1, 0)), constant_values=True)
    return np.cumsum(walls).reshape(walls.shape)[:, 1:]


def spread(free, seeds):
    """Every free cell joined to a seed cell: fill whole stretches along the rows, then the columns, until nothing new fills."""
    lines = _runs(free), _runs(free.T).T
    reached, before = seeds & free, 0
    while (now := np.count_nonzero(reached)) > before:
        before = now
        for line in lines:
            hit = np.zeros(line.max() + 1, bool)
            hit[line[reached]] = True
            reached = free & hit[line]
    return reached


def _flood(free, i, j):
    seeds = np.zeros_like(free)
    seeds[i, j] = True
    return spread(free, seeds)


def problems(home, margin=0.2):
    """What is wrong with this home, in plain English. Empty means good."""
    return list(_problems(json.dumps(home, sort_keys=True, default=lambda v: v.tolist()), margin, E.RADIUS, E.GOAL_RADIUS))


@functools.lru_cache(maxsize=4096)
def _problems(key, margin, radius, goal_radius):
    """problems() for one exact home, margin and body size, remembered."""
    home = json.loads(key)
    found = []
    need = 2 * radius + margin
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
    gx, gy = np.meshgrid(*axes, indexing="ij")
    reached = np.zeros_like(free)
    if not free[i, j]:
        found.append("the start is not free floor")
    else:
        reached = _flood(free, i, j)
        if (free & ~reached).any():
            found.append(f"{int((free & ~reached).sum())} spots of floor are unreachable from the start")
        for n, (x0, y0, x1, y1) in enumerate(home["rooms"]):
            if not (reached & (gx >= x0) & (gx <= x1) & (gy >= y0) & (gy <= y1)).any():
                found.append(f"room {n} has no reachable floor")
    if not (reached & (np.hypot(gx - home["nest"][0], gy - home["nest"][1]) < goal_radius)).any():
        found.append("the nest is unreachable from the start")
    return tuple(found)


def fixtures():
    """Every home Godot and Blender check themselves against."""
    out = []
    for s in FIXTURE_SEEDS:
        for level in range(LEVELS + 1):
            home = make_home(s, level)
            for piece, flag in zip(home["furniture"], solid(home)):
                piece["solid"] = flag
            out.append(home)
    return {"hold_height": HOLD_HEIGHT, "solid_top": SOLID_TOP, "homes": out}


if __name__ == "__main__":
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(fixtures(), separators=(",", ":")) + "\n", encoding="utf-8", newline="\n")
    print("wrote", OUT)
