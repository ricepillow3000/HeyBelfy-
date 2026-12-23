"""Turn a real floor plan (a Swiss Dwellings apartment saved by fetch_real_home.py) into a furnished house: the Godot house for the gallery and the Python home Belfy flies in, both from one 5 cm grid at 1:1 scale.

Run: python real_home.py --plan ../data/real_homes/site85_10aa8e7b.json   (no --plan: every plan in sim/data/real_homes), writes sim/godot/fixtures/real_<plan>.json
"""
import argparse
import functools
import json
import math
import pathlib
import re
import struct

import numpy as np

import belfy_env as E
import homes

ROOT = pathlib.Path(__file__).resolve().parents[1]
GODOT = ROOT / "godot"
PLANS = ROOT / "data" / "real_homes"
STEP = 0.05
SNAP_DEG = 2.0
SHELL = 0.35
CEILING = 2.6
RAILING = 1.0
DOOR_CLEAR = 0.9
PERSON_CLEAR = 0.35
BELFY_GAP = 1.0
NEST_INSET = (0.3, 0.45)
RUG = (2.0, 1.4)
TABLE_GAP = (0.4, 0.45, 0.5, 0.55, 0.6)
FRONT_CAP = 3.0
SCORE_TRIPS = 20
SIDES = "SNWE"
OUT_DIR = {"S": (0, -1), "N": (0, 1), "W": (-1, 0), "E": (1, 0)}
OPPOSITE = {"S": "N", "N": "S", "W": "E", "E": "W"}
CATALOG = {
    "sofa": "res://models/cc0/sofa_02.glb",
    "bed": "res://models/cc0/gothicbed_01.glb",
    "coffee_table": "res://models/cc0/coffeetable_01.glb",
    "side_table": "res://models/cc0/side_table_01.glb",
    "lamp": "res://models/cc0/desk_lamp_arm_01.glb",
    "plant": "res://models/cc0/potted_plant_02.glb",
    "plant_small": "res://models/cc0/potted_plant_04.glb",
    "shelf": "res://models/cc0/shelf_01.glb",
    "armchair": "res://models/cc0/armchair_01.glb",
    "chair": "res://models/cc0/painted_wooden_chair_01.glb",
    "desk": "res://models/cc0/wooden_table_02.glb",
    "tv_stand": "res://models/cc0/small_wooden_table_01.glb",
    "tv": "res://models/cc0/television_01.glb",
    "bookshelf": "res://models/cc0/wooden_display_shelves_01.glb",
    "books": "res://models/cc0/book_encyclopedia_set_01.glb",
    "art": "res://models/cc0/hanging_picture_frame_02.glb",
    "toilet": "res://models/furniture/toilet.glb",
    "bathtub": "res://models/furniture/bathtub.glb",
    "towel_rail": "res://models/furniture/towel_rail.glb",
}
YAW = {"bookshelf": -math.pi / 2}
NO_MODEL = {"floor_lamp": (0.35, 0.35, 1.6), "fish_tank": (1.22, 0.46, 1.28), "house_plant": (0.5, 0.5, 1.5), "stove": (0.76, 0.66, 0.91),
            "range_hood": (0.76, 0.5, 0.6), "wall_cabinet": (1.8, 0.33, 0.76), "fridge": (0.91, 0.74, 1.78), "dining_table": (1.4, 0.8, 0.74),
            "dining_chair": (0.45, 0.51, 0.95), "hanging_lamp": (0.45, 0.45, 0.3), "washing_machine": (0.69, 0.8, 0.98), "drying_rack": (1.73, 0.57, 1.03),
            "coat_stand": (0.5, 0.5, 1.75)}
UNDERSIDE = {"wall_cabinet": 1.37, "range_hood": 1.6, "hanging_lamp": 1.49, "towel_rail": 1.189}
TOPS = {"side_table": "lamp", "tv_stand": "tv", "bookshelf": "books"}
LOOSE_DECOR = ("floor_lamp",)
BEDROOMS = ("BEDROOM", "ROOM")
_BED = (("bed", "wall"), ("art", "above"), ("side_table", "beside"), ("side_table", "beside"), ("desk", "wall"), ("chair", "tuck"), ("art", "above"),
        ("plant", "corner"), ("plant_small", "corner"))
DINING = (("dining_table", "middle"), *(("dining_chair", "around"),) * 4, ("hanging_lamp", "hang"))
RULES = {
    "LIVING_ROOM": (("sofa", "wall"), ("art", "above"), ("coffee_table", "front"), ("side_table", "beside"), ("floor_lamp", "beside"), ("armchair", "seat"),
                    ("tv_stand", "opposite"), ("bookshelf", "wall"), ("shelf", "wall"), *DINING, ("fish_tank", "wall"), ("house_plant", "corner"),
                    ("plant", "corner"), ("plant", "corner"), ("plant_small", "corner")),
    "BEDROOM": _BED,
    "ROOM": _BED,
    "KITCHEN": (("fridge", "beside"), *DINING, ("washing_machine", "wall"), ("plant", "corner")),
    "BATHROOM": (("washing_machine", "wall"), ("towel_rail", "wall"), ("plant_small", "corner")),
    "CORRIDOR": (("coat_stand", "corner"), ("drying_rack", "wall"), ("plant_small", "corner")),
    "BALCONY": (("drying_rack", "wall"), ("plant", "corner")),
}
FACES = {"seat": "coffee_table", "tuck": "desk", "around": "dining_table"}
FIRST = ("BATHROOM", "KITCHEN")
ONCE = ("dining_table", "washing_machine", "drying_rack")
INSTEAD = {"house_plant": "fish_tank"}
OFF_WINDOWS = ("fridge", "towel_rail")
USED = ("toilet", "sink", "bathtub", "kitchen_counter", "stove", "fridge", "washing_machine", "fish_tank", "tv_stand")
LONG = ("bathtub", "kitchen_counter")
USE_CLEAR = 0.6
STORAGE = ("shelf", "bookshelf", "desk")
HOSTS = {"art": ("sofa", "bed", "desk"), "side_table": ("sofa", "bed"), "floor_lamp": ("sofa",), "fridge": ("kitchen_counter",), "hanging_lamp": ("dining_table",)}
ART_GAP = 0.25
ART_TOP = CEILING - 0.2
SEAT_GAP = 0.3
TV_REACH = 6.0
WINDOW_MIN = 0.4
FIXTURE_MIN_SCALE = 0.8
FIXTURE_HEIGHT = {"toilet": 0.78, "bathtub": 0.55}
REACH_SHARE = 0.99
MODEL_FIXTURES = ("TOILET", "BATHTUB")
BOX_FIXTURES = {"KITCHEN": "kitchen_counter", "SINK": "sink"}
PEOPLE = (("LIVING_ROOM", "a", "happy"), (BEDROOMS, "b", "sad"))


def _rings(wkt):
    return [np.array([[float(v) for v in p.split()] for p in ring.split(",")]) for ring in re.findall(r"\(([^()]+)\)", wkt)]


def _area(ring):
    x, y = ring.T
    return abs(np.dot(x, np.roll(y, 1)) - np.dot(y, np.roll(x, 1))) / 2


def load_plan(path):
    """The apartment's rows as entities: kind (area, opening, separator, feature), subtype, rings of points, height and elevation."""
    data = json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    ents = [{"kind": r["entity_type"], "sub": r["entity_subtype"], "rings": _rings(r["geometry"]),
             "height": float(r["height"] or 0), "elevation": float(r["elevation"] or 0)} for r in data["rows"]]
    return {"name": pathlib.Path(path).stem, "site": data["site_id"], "apartment": data["apartment_id"], "credits": data["CREDITS"], "ents": ents}


def main_turn(ents):
    """The turn in degrees that lines the walls up with x and y: the length-weighted average edge direction, folded to a quarter turn."""
    total = 0j
    for e in ents:
        if e["kind"] in ("separator", "area"):
            for ring in e["rings"]:
                d = np.diff(ring, axis=0)
                total += np.sum(np.hypot(*d.T) * np.exp(4j * np.arctan2(d[:, 1], d[:, 0])))
    return math.degrees(np.angle(total) / 4)


def off_axis(ents, turn):
    """The worst edge, 0.3 m or longer, still off x or y after the turn, in degrees."""
    worst = 0.0
    for e in ents:
        for ring in e["rings"]:
            d = np.diff(ring, axis=0)
            a = (np.degrees(np.arctan2(d[:, 1], d[:, 0])) - turn) % 90
            off = np.minimum(a, 90 - a)[np.hypot(*d.T) >= 0.3]
            worst = max(worst, float(off.max(initial=0)))
    return worst


def _inside(ring, px, py):
    hit = np.zeros(px.shape, bool)
    for (x0, y0), (x1, y1) in zip(ring, np.roll(ring, 1, axis=0)):
        cross = (y0 > py) != (y1 > py)
        with np.errstate(divide="ignore", invalid="ignore"):
            hit ^= cross & (px < (x1 - x0) * (py - y0) / (y1 - y0) + x0)
    return hit


def _rects(mask):
    """A mask as few axis-aligned rects (cell units), greedy: run right along y, then grow along x."""
    m = mask.copy()
    out = []
    for i, j in np.argwhere(m):
        if not m[i, j]:
            continue
        j1 = j
        while j1 < m.shape[1] and m[i, j1]:
            j1 += 1
        i1 = i + 1
        while i1 < m.shape[0] and m[i1, j:j1].all():
            i1 += 1
        m[i:i1, j:j1] = False
        out.append([int(i), int(j), int(i1), int(j1)])
    return out


def _m(r):
    return [round(v * STEP, 4) for v in r]


def _grow(mask, n):
    out = mask.copy()
    for _ in range(n):
        g = out.copy()
        g[1:] |= out[:-1]
        g[:-1] |= out[1:]
        out = g.copy()
        out[:, 1:] |= g[:, :-1]
        out[:, :-1] |= g[:, 1:]
    return out


def _cells(m):
    return round(m / STEP)


def _no_slivers(mask):
    return _fill(mask.shape, [r for r in _rects(mask) if max(r[2] - r[0], r[3] - r[1]) * STEP >= WINDOW_MIN])


def raster(plan):
    """Turn the plan, put it on the 5 cm grid and give every cell what it is."""
    turn = main_turn(plan["ents"])
    c, s = math.cos(math.radians(-turn)), math.sin(math.radians(-turn))
    rot = np.array([[c, -s], [s, c]])
    ents = [{**e, "rings": [r @ rot.T for r in e["rings"]]} for e in plan["ents"]]
    pts = np.vstack([r for e in ents for r in e["rings"]])
    lo = pts.min(axis=0) - SHELL - STEP
    ents = [{**e, "rings": [r - lo for r in e["rings"]]} for e in ents]
    n = np.ceil((pts.max(axis=0) - lo + SHELL + STEP) / STEP).astype(int)
    px, py = np.meshgrid((np.arange(n[0]) + 0.5) * STEP, (np.arange(n[1]) + 0.5) * STEP, indexing="ij")

    def mask(e):
        out = np.zeros(px.shape, bool)
        for ring in e["rings"]:
            out ^= _inside(ring, px, py)
        return out

    floor = min(e["elevation"] for e in ents if e["kind"] == "area")
    rooms, taken = [], np.zeros(px.shape, bool)
    for e in (e for e in ents if e["kind"] == "area"):
        m = mask(e) & ~taken
        taken |= m
        rooms.append({"type": e["sub"], "mask": m, "plan_area": sum(_area(r) for r in e["rings"])})
    doors = [{"mask": mask(e) & ~taken, "height": e["height"], "entrance": e["sub"] == "ENTRANCE_DOOR"} for e in ents if e["kind"] == "opening" and "DOOR" in e["sub"]]
    walk = taken | np.any([d["mask"] for d in doors], axis=0)
    shell = _grow(walk, _cells(SHELL)) & ~walk
    windows = [{"mask": _no_slivers(_grow(mask(e), 1) & shell), "sill": round(e["elevation"] - floor, 3), "top": round(e["elevation"] - floor + e["height"], 3)} for e in ents if e["sub"] == "WINDOW"]
    railing = _grow(np.any([mask(e) for e in ents if e["sub"] == "RAILING"] or [np.zeros(px.shape, bool)], axis=0), _cells(SHELL) + 1) & shell
    fixtures = [{"type": e["sub"], "mask": mask(e) & taken, "height": e["height"], "lift": round(e["elevation"] - floor, 3)} for e in ents if e["kind"] == "feature"]
    return {"turn": turn, "off_axis": off_axis(plan["ents"], turn), "shape": tuple(n), "rooms": rooms, "doors": doors, "walk": walk, "shell": shell,
            "windows": windows, "railing": railing, "fixtures": fixtures}


@functools.cache
def glb_bounds(path):
    """The (min, max) corners in meters of a .glb's meshes, with every node's move, turn and scale applied."""
    data = pathlib.Path(path).read_bytes()
    size = struct.unpack("<I", data[12:16])[0]
    g = json.loads(data[20:20 + size])
    lo, hi = np.full(3, np.inf), np.full(3, -np.inf)

    def matrix(node):
        if "matrix" in node:
            return np.array(node["matrix"]).reshape(4, 4).T
        x, y, z, w = node.get("rotation", [0, 0, 0, 1])
        r = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                      [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                      [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
        m = np.eye(4)
        m[:3, :3] = r * np.array(node.get("scale", [1, 1, 1]))
        m[:3, 3] = node.get("translation", [0, 0, 0])
        return m

    def walk(i, parent):
        nonlocal lo, hi
        node = g["nodes"][i]
        m = parent @ matrix(node)
        for prim in g["meshes"][node["mesh"]]["primitives"] if "mesh" in node else []:
            acc = g["accessors"][prim["attributes"]["POSITION"]]
            box = np.array([acc["min"], acc["max"]])
            corners = np.array([[box[a, 0], box[b, 1], box[c, 2], 1] for a in (0, 1) for b in (0, 1) for c in (0, 1)]) @ m.T
            lo, hi = np.minimum(lo, corners[:, :3].min(0)), np.maximum(hi, corners[:, :3].max(0))
        for k in node.get("children", []):
            walk(k, m)

    for i in g["scenes"][g.get("scene", 0)]["nodes"]:
        walk(i, np.eye(4))
    return lo, hi


def model_size(kind):
    """Width (x), depth (z) and height (y) of a catalog model in meters, read from its file and turned by its YAW; or a NO_MODEL size."""
    if kind in NO_MODEL:
        return NO_MODEL[kind]
    lo, hi = glb_bounds(GODOT / CATALOG[kind].removeprefix("res://"))
    w, d = float(hi[0] - lo[0]), float(hi[2] - lo[2])
    return (d, w, float(hi[1] - lo[1])) if kind in YAW else (w, d, float(hi[1] - lo[1]))


def _window_sum(mask, fx, fy):
    s = np.pad(mask.astype(np.int32).cumsum(0).cumsum(1), ((1, 0), (1, 0)))
    return s[fx:, fy:] - s[:-fx, fy:] - s[fx:, :-fy] + s[:-fx, :-fy]


def _foot(kind, side, scale=1.0):
    w, d, _ = model_size(kind)
    a, b = math.ceil(w * scale / STEP - 1e-6), math.ceil(d * scale / STEP - 1e-6)
    return (a, b) if side in "SN" else (b, a)


def _cell_rect(i, j, fx, fy):
    return [int(i), int(j), int(i + fx), int(j + fy)]


def _fill(shape, rects):
    m = np.zeros(shape, bool)
    for r in rects:
        m[r[0]:r[2], r[1]:r[3]] = True
    return m


def _strip_wall(wall, r, side):
    i0, j0, i1, j1 = r
    nx, ny = wall.shape
    strip = {"S": (slice(i0, i1), j0 - 1), "N": (slice(i0, i1), j1), "W": (i0 - 1, slice(j0, j1)), "E": (i1, slice(j0, j1))}[side]
    for k, lim in zip(strip, (nx, ny)):
        if isinstance(k, int) and not 0 <= k < lim:
            return True
    return bool(wall[strip].all())


def _front(free, r, side):
    i0, j0, i1, j1 = r
    ci, cj = (i0 + i1) // 2, (j0 + j1) // 2
    dx, dy = OUT_DIR[side]
    i, j = (ci, j1) if side == "S" else (ci, j0 - 1) if side == "N" else (i1, cj) if side == "W" else (i0 - 1, cj)
    n = 0
    while 0 <= i < free.shape[0] and 0 <= j < free.shape[1] and free[i, j] and n * STEP < FRONT_CAP:
        i, j, n = i - dx, j - dy, n + 1
    return n * STEP


def against_wall(room, free, wall, kind, corner=False):
    """Every spot where this piece fits in the room's free floor with its back on a wall (and a side too, for a corner), as (cell rect, wall side)."""
    found = []
    for side in SIDES:
        fx, fy = _foot(kind, side)
        if fx > free.shape[0] or fy > free.shape[1]:
            continue
        fits = _window_sum(free & room, fx, fy) == fx * fy
        for i, j in np.argwhere(fits):
            r = _cell_rect(i, j, fx, fy)
            if not _strip_wall(wall, r, side):
                continue
            if corner and not any(_strip_wall(wall, r, s) for s in ("WE" if side in "SN" else "SN")):
                continue
            found.append((r, side))
    return found


def _centre(r):
    return np.array([(r[0] + r[2]) / 2, (r[1] + r[3]) / 2]) * STEP


def door_keepout(doors, shape):
    """The clear box in front of every door, both sides: the door's width by DOOR_CLEAR."""
    keep = np.zeros(shape, bool)
    for d in doors:
        idx = np.argwhere(d["mask"])
        if not len(idx):
            continue
        (i0, j0), (i1, j1) = idx.min(0), idx.max(0) + 1
        n = _cells(DOOR_CLEAR)
        if i1 - i0 < j1 - j0:
            keep[max(i0 - n, 0):i1 + n, j0:j1] = True
        else:
            keep[i0:i1, max(j0 - n, 0):j1 + n] = True
    return keep


def _snug(r, side, w, d):
    """The rect in meters of a w by d piece in its cells r: its back flat on its wall, centred along it."""
    a, b = (w, d) if side in "SN" else (d, w)
    x, y = _centre(r)
    x0 = {"W": r[0] * STEP, "E": r[2] * STEP - a}.get(side, x - a / 2)
    y0 = {"S": r[1] * STEP, "N": r[3] * STEP - b}.get(side, y - b / 2)
    return [round(float(v), 4) for v in (x0, y0, x0 + a, y0 + b)]


def _piece(kind, r, side, room, lift=None, scale=1.0):
    w, d, h = (v * scale for v in model_size(kind))
    return {"type": kind, "model": CATALOG.get(kind, ""), "rect": _snug(r, side, w, d), "cells": r, "wall": side, "height": round(h, 3),
            "lift": round(UNDERSIDE.get(kind, 0.0) if lift is None else lift, 3), "room": room, "scale": round(scale, 4), "yaw": round(YAW.get(kind, 0.0), 4),
            **({"mounted": True} if kind in UNDERSIDE else {})}


def _deep(r, side, n):
    """The floor along r's stretch of its wall, n cells out from it."""
    i0, j0, i1, j1 = r
    return {"S": [i0, j0, i1, j0 + n], "N": [i0, max(j1 - n, 0), i1, j1], "W": [i0, j0, i0 + n, j1], "E": [max(i1 - n, 0), j0, i1, j1]}[side]


def _standing_room(shape, r, side):
    """The floor USE_CLEAR deep where someone stands to use the piece in r."""
    return _fill(shape, [_deep(r, side, (r[3] - r[1] if side in "SN" else r[2] - r[0]) + _cells(USE_CLEAR))]) & ~_fill(shape, [r])


def _bare(grid):
    """The walls with no window in them."""
    return ~grid["walk"] & ~np.any([w["mask"] for w in grid["windows"]] or [np.zeros(grid["shape"], bool)], axis=0)


def _fit_kitchen(grid, furniture):
    """The plan's counter with a stove cut into it and a hood over that, where the most wall cabinets still fit over the rest. Returns every piece and what had no room."""
    shape, bare = grid["shape"], _bare(grid)
    left = []
    for k in {p["room"] for p in furniture if p["type"] == "kitchen_counter"}:
        counter = _fill(shape, [p["cells"] for p in furniture if p["type"] == "kitchen_counter" and p["room"] == k])
        floor = grid["rooms"][k]["mask"] & ~_fill(shape, [p["cells"] for p in furniture])
        fits = []
        for hood, side in against_wall(counter, counter, bare, "range_hood"):
            stove = _deep(hood, side, _foot("stove", "S")[1])
            if (_fill(shape, [stove]) & ~counter & ~floor).any() or (_standing_room(shape, stove, side) & ~floor).any():
                continue
            over, cabinets = counter & ~_fill(shape, [hood]), []
            while spots := against_wall(over, over, bare, "wall_cabinet"):
                cabinets.append(_piece("wall_cabinet", *spots[0], k))
                over = over & ~_fill(shape, [spots[0][0]])
            fits.append((len(cabinets), -np.linalg.norm(_centre(hood) - np.argwhere(counter).mean(0) * STEP), stove, [_piece("stove", stove, side, k), _piece("range_hood", hood, side, k), *cabinets]))
        n, _, stove, new = max(fits, key=lambda f: f[:2], default=(0, 0, None, []))
        left += [{"room": k, "type": kind} for kind, ok in (("stove", new), ("range_hood", new), ("wall_cabinet", n)) if not ok]
        if stove:
            furniture = [q for p in furniture for q in ([{**p, "rect": _m(r), "cells": r} for r in homes._minus(p["cells"], stove)] if p["type"] == "kitchen_counter" else [p])] + new
    return furniture, left


def _place_fixtures(grid, wall):
    out = []
    done = np.zeros(grid["shape"], bool)
    for f in grid["fixtures"]:
        mask = f["mask"] & ~done
        done |= f["mask"]
        idx = np.argwhere(mask)
        if not len(idx):
            continue
        r = [*map(int, idx.min(0)), *map(int, idx.max(0) + 1)]
        room = next(k for k, rm in enumerate(grid["rooms"]) if rm["mask"][tuple(idx[0])])
        if f["type"] in MODEL_FIXTURES:
            kind = f["type"].lower()
            best = max(SIDES, key=lambda s: _wall_touch(wall, r, s))
            w, d, _ = model_size(kind)
            along, across = (r[2] - r[0], r[3] - r[1]) if best in "SN" else (r[3] - r[1], r[2] - r[0])
            scale = min(1.0, along * STEP / w, across * STEP / d)
            if scale < FIXTURE_MIN_SCALE:
                out.append({"type": kind, "model": "", "rect": _m(r), "cells": r, "wall": best, "height": FIXTURE_HEIGHT[kind], "lift": 0.0, "room": room,
                            "plan": True, "scale": 1.0, "yaw": 0.0})
                continue
            fx, fy = _foot(kind, best, scale)
            mid = ((r[0] + r[2] - fx) // 2, (r[1] + r[3] - fy) // 2)
            c = (r[0] if best == "W" else r[2] - fx if best == "E" else mid[0], r[1] if best == "S" else r[3] - fy if best == "N" else mid[1])
            out.append({**_piece(kind, _cell_rect(*c, fx, fy), best, room, scale=scale), "plan": True})
        elif f["type"] in BOX_FIXTURES:
            out += [{"type": BOX_FIXTURES[f["type"]], "model": "", "rect": _m(b), "cells": b, "wall": max(SIDES, key=lambda s: _wall_touch(wall, b, s)),
                     "height": f["height"], "lift": f["lift"], "room": room, "mounted": f["lift"] > 0, "plan": True, "scale": 1.0, "yaw": 0.0} for b in _rects(mask)]
    return out


def _wall_touch(wall, r, side):
    """How far from a wall the rect's side is, as minus cells, 0 if it touches: bigger is closer."""
    for k in range(_cells(1.0)):
        dx, dy = OUT_DIR[side]
        if _strip_wall(wall, [r[0] + dx * k, r[1] + dy * k, r[2] + dx * k, r[3] + dy * k], side):
            return -k
    return -999


def furnish(grid):
    """Fixtures from the plan, then each room's pieces by its rules, then the rug, lamps, people, nest and start. What a rule asks for and has no room goes in left."""
    shape = grid["shape"]
    wall = ~grid["walk"]
    keep = door_keepout(grid["doors"], shape)
    furniture, left = _fit_kitchen(grid, _place_fixtures(grid, wall))
    taken = _fill(shape, [p["cells"] for p in furniture])
    for p in furniture:
        if p["type"] in USED:
            keep |= max((_standing_room(shape, p["cells"], s) & grid["walk"] & ~taken for s in (SIDES if p["type"] in LONG else p["wall"])), key=np.sum)
    decor = []
    for k, room in sorted(enumerate(grid["rooms"]), key=lambda r: (*FIRST, r[1]["type"]).index(r[1]["type"])):
        made = {p["type"]: (p["cells"], p["wall"]) for p in furniture if p["room"] == k}
        index = {p["type"]: i for i, p in enumerate(furniture) if p["room"] == k}
        for kind, how in RULES.get(room["type"], ()):
            if (kind in ONCE and any(p["type"] == kind for p in furniture)) or INSTEAD.get(kind) in made or (how in FACES and FACES[how] not in made):
                continue
            if how == "hang":
                host = _host(kind, made)
                if host:
                    r, side = made[host]
                    fx, fy = _foot(kind, side)
                    furniture.append({**_piece(kind, _cell_rect((r[0] + r[2] - fx) // 2, (r[1] + r[3] - fy) // 2, fx, fy), side, k), "over": index[host]})
                continue
            if how == "above":
                crowned = {p["over"] for p in furniture if "over" in p}
                host = next((h for h in HOSTS[kind] if h in made and index[h] not in crowned), None)
                art = host and _above(kind, made[host], furniture[index[host]], index[host], wall, k)
                if art:
                    furniture.append(art)
                continue
            free = room["mask"] & ~taken & ~keep
            back = _bare(grid) if kind in OFF_WINDOWS else wall
            spots = _spots(kind, how, room["mask"], free, back, made, grid["doors"], taken & room["mask"]) or _fallback(kind, how, room["mask"], free, back, made, grid["doors"])
            if kind in USED:
                spots = [s for s in spots if not (_standing_room(shape, *s) & (taken | ~room["mask"])).any()]
            cut = _cut_off(grid, taken)
            r, side = next((s for s in spots if not (_cut_off(grid, taken | _fill(shape, [s[0], *(_seats(s[0], free) if kind == "dining_table" else ())])) & ~cut).any()), (None, None))
            if r is None:
                left.append({"room": k, "type": kind})
                continue
            if kind in USED:
                keep |= _standing_room(shape, r, side)
            taken |= _fill(shape, [r])
            if kind in LOOSE_DECOR:
                decor.append({"type": kind, "rect": _m(r), "cells": r, "room": k, "height": model_size(kind)[2]})
                continue
            piece = _piece(kind, r, side, k)
            if how in FACES:
                piece["faces"] = index[FACES[how]]
            made[kind], index[kind] = (r, side), len(furniture)
            furniture.append(piece)
        if "coffee_table" in made:
            rug = _rug(made, room["mask"], taken, furniture)
            if rug:
                decor.append({"type": "rug", "rect": _m(rug), "cells": rug, "room": k})
    for i, p in enumerate(furniture):
        if p["type"] in TOPS and not p.get("plan"):
            top = TOPS[p["type"]]
            decor.append({"type": top, "model": CATALOG[top], "on": i, "wall": p["wall"], "height": round(model_size(top)[2], 3)})
    return furniture, decor, keep, left


def _reach(free, seeds):
    reached = seeds & free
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


def _cut_off(grid, taken):
    """The home's open floor, Belfy-wide, that she can't get to from the front door: a new piece or person must not add to it."""
    open_ = grid["walk"] & ~taken
    clear = open_ & ~_grow(~open_, _cells(E.RADIUS))
    return clear & ~_reach(clear, door_keepout([d for d in grid["doors"] if d["entrance"]] or grid["doors"], grid["shape"]))


def _host(kind, made):
    return next((h for h in HOSTS.get(kind, ("sofa", "bed")) if h in made), None)


def _above(kind, host, hp, i, wall, room):
    """A picture centred over its host on the host's wall, ART_GAP over its top, never past ART_TOP."""
    r, side = host
    fx, fy = _foot(kind, side)
    h = model_size(kind)[2]
    lift = min(hp["lift"] + hp["height"] + ART_GAP, ART_TOP - h)
    ci, cj = (r[0] + r[2] - fx) // 2, (r[1] + r[3] - fy) // 2
    c = _cell_rect(*{"S": (ci, r[1]), "N": (ci, r[3] - fy), "W": (r[0], cj), "E": (r[2] - fx, cj)}[side], fx, fy)
    if lift < hp["lift"] + hp["height"] + 0.15 or not _strip_wall(wall, c, side):
        return None
    return {**_piece(kind, c, side, room, lift=lift), "mounted": True, "over": i}


def _spots(kind, how, room, free, wall, made, doors, inroom):
    if how == "front":
        r, side = made["sofa"]
        fx, fy = _foot(kind, side)
        ci, cj = (r[0] + r[2] - fx) // 2, (r[1] + r[3] - fy) // 2
        out = []
        for gap in map(_cells, TABLE_GAP):
            cand = {"S": (ci, r[3] + gap), "N": (ci, r[1] - gap - fy), "W": (r[2] + gap, cj), "E": (r[0] - gap - fx, cj)}[side]
            c = _cell_rect(*cand, fx, fy)
            if min(c) >= 0 and c[2] <= free.shape[0] and c[3] <= free.shape[1] and free[c[0]:c[2], c[1]:c[3]].all():
                out.append((c, side))
        return out
    if how == "seat":
        return _seat(kind, made.get("coffee_table"), free)
    if how == "tuck":
        if "desk" not in made:
            return []
        r, side = made["desk"]
        back = OPPOSITE[side]
        fx, fy = _foot(kind, back)
        ci, cj = (r[0] + r[2] - fx) // 2, (r[1] + r[3] - fy) // 2
        slide = range(r[0], r[2] - fx + 1) if side in "SN" else range(r[1], r[3] - fy + 1)
        out = []
        for s in sorted(slide, key=lambda s: abs(s - (ci if side in "SN" else cj))):
            c = _cell_rect(*{"S": (s, r[3]), "N": (s, r[1] - fy), "W": (r[2], s), "E": (r[0] - fx, s)}[side], fx, fy)
            if _free(free, c):
                out.append((c, back))
        return out
    if how == "middle":
        clear = _distance(~free, 2.0)
        out = []
        for side in "SW":
            fx, fy = _foot(kind, side)
            for i, j in np.argwhere(_window_sum(free, fx, fy) == fx * fy):
                r = _cell_rect(i, j, fx, fy)
                out.append((len(_seats(r, free)), clear[i + fx // 2, j + fy // 2], r, side))
        return [(r, side) for seats, _, r, side in sorted(out, key=lambda o: o[:2], reverse=True) if seats >= 2]
    if how == "around":
        return [s for s in _around(made["dining_table"][0]) if _free(free, s[0])]
    if how == "opposite":
        if "sofa" not in made:
            return []
        r, side = made["sofa"]
        ax = 0 if side in "SN" else 1
        c = _centre(r)
        spots = [s for s in against_wall(room, free, wall, kind) if s[1] == OPPOSITE[side] and abs(_centre(s[0])[1 - ax] - c[1 - ax]) <= TV_REACH]
        return sorted(spots, key=lambda s: abs(_centre(s[0])[ax] - c[ax]))
    if how == "beside":
        host = _host(kind, made)
        if not host:
            return []
        r, side = made[host]
        fx, fy = _foot(kind, side)
        out = []
        back = {"S": r[1], "N": r[3] - fy, "W": r[0], "E": r[2] - fx}[side]
        if side in "SN":
            cands = [_cell_rect(i, back, fx, fy) for i in (r[0] - fx - 1, r[2] + 1)]
        else:
            cands = [_cell_rect(back, j, fx, fy) for j in (r[1] - fy - 1, r[3] + 1)]
        for c in cands:
            if min(c) >= 0 and c[2] <= free.shape[0] and c[3] <= free.shape[1] and free[c[0]:c[2], c[1]:c[3]].all() and _strip_wall(wall, c, side):
                out.append((c, side))
        return out
    spots = against_wall(room, free, wall, kind, corner=how == "corner")
    if how in ("corner", "far"):
        centres = [_centre([*map(int, np.argwhere(d["mask"]).min(0)), *map(int, np.argwhere(d["mask"]).max(0) + 1)]) for d in doors if d["mask"].any()]
        return sorted(spots, key=lambda s: -min(np.linalg.norm(_centre(s[0]) - c) for c in centres))
    sofa = _centre(made["sofa"][0]) if "sofa" in made else None
    mid = np.argwhere(room).mean(0) * STEP

    def score(s):
        front = _front(free | _fill(free.shape, [s[0]]), s[0], s[1])
        away = np.linalg.norm(_centre(s[0]) - sofa) if sofa is not None and kind in STORAGE else -np.linalg.norm(_centre(s[0]) - mid)
        side = kind in ("sofa", "bed") and bool(_spots("side_table", "beside", room, free & ~_fill(free.shape, [s[0]]), wall, {kind: s}, doors, inroom))
        return (round(min(front, 2.5 if kind not in STORAGE else 0.9), 1), side, away)

    return sorted(spots, key=score, reverse=True)


def _free(free, c):
    return min(c) >= 0 and c[2] <= free.shape[0] and c[3] <= free.shape[1] and bool(free[c[0]:c[2], c[1]:c[3]].all())


def _around(r):
    """Where dining chairs go round a table, backs out: two along each long side, then one at each end."""
    out = []
    for back in ("SNWE" if r[2] - r[0] > r[3] - r[1] else "WESN"):
        fx, fy = _foot("dining_chair", back)
        a = 0 if back in "SN" else 1
        for part in (1, 3) if len(out) < 4 else (2,):
            c = r[a] + (r[a + 2] - r[a]) * part // 4 - (fx, fy)[a] // 2
            out.append((_cell_rect(*{"S": (c, r[1] - fy), "N": (c, r[3]), "W": (r[0] - fx, c), "E": (r[2], c)}[back], fx, fy), back))
    return out


def _seats(r, free):
    """The floor of the chairs that fit round a table, 4 at most."""
    return [c for c, _ in _around(r) if _free(free, c)][:4]


def _seat(kind, table, free):
    """An armchair SEAT_GAP off either end of the coffee table, or across it from the sofa, its front to the table."""
    if not table:
        return []
    r, side = table
    out = []
    g = _cells(SEAT_GAP)
    for back in ("EW" if side in "SN" else "NS") + OPPOSITE[side]:
        fx, fy = _foot(kind, back)
        ci, cj = (r[0] + r[2] - fx) // 2, (r[1] + r[3] - fy) // 2
        c = _cell_rect(*{"E": (r[2] + g, cj), "W": (r[0] - g - fx, cj), "N": (ci, r[3] + g), "S": (ci, r[1] - g - fy)}[back], fx, fy)
        if _free(free, c):
            out.append((c, back))
    return out


def _fallback(kind, how, room, free, wall, made, doors):
    """When the rule's own spot is taken: a side table goes on the nearest free wall to its host, a plant on the wall spot farthest from the doors."""
    host = _host(kind, made)
    if how == "beside" and host:
        return sorted(against_wall(room, free, wall, kind), key=lambda s: np.linalg.norm(_centre(s[0]) - _centre(made[host][0])))
    if how == "corner":
        return _spots(kind, "far", room, free, wall, made, doors, None)
    return []


def _rug(made, room, taken, furniture):
    r, side = made["coffee_table"]
    s, _ = made["sofa"]
    lo = np.minimum(r[:2], s[:2])
    hi = np.maximum(r[2:], s[2:])
    c = (lo + hi) / 2
    other = taken.copy()
    for p in furniture:
        if p["type"] == "coffee_table":
            other[p["cells"][0]:p["cells"][2], p["cells"][1]:p["cells"][3]] = False
    for shrink in np.arange(0, 1.0, 0.1):
        a, b = (_cells(RUG[0] - shrink), _cells(RUG[1] - shrink))
        fx, fy = (a, b) if side in "SN" else (b, a)
        i0, j0 = int(round(c[0] - fx / 2)), int(round(c[1] - fy / 2))
        if side == "S":
            j0 = s[3] - _cells(0.15)
        elif side == "N":
            j0 = s[1] + _cells(0.15) - fy
        elif side == "W":
            i0 = s[2] - _cells(0.15)
        else:
            i0 = s[0] + _cells(0.15) - fx
        rug = _cell_rect(i0, j0, fx, fy)
        inside = min(rug) >= 0 and rug[2] <= room.shape[0] and rug[3] <= room.shape[1]
        if inside and room[rug[0]:rug[2], rug[1]:rug[3]].all():
            return rug
    return None


def _distance(blocked, cap):
    """Cells to the nearest blocked cell, in meters, up to cap."""
    d = np.full(blocked.shape, cap)
    seen = blocked.copy()
    for n in range(_cells(cap)):
        d[seen & (d == cap)] = n * STEP
        seen = _grow(seen, 1)
    return d


def _cover(rect):
    """The grid cells under a rect in meters, rounded outward."""
    return tuple(slice(math.floor(rect[k] / STEP), math.ceil(rect[k + 2] / STEP)) for k in (0, 1))


def person_box(p):
    """The floor rect and height of a person's pose model, turned the way they face, as Godot shows them."""
    lo, hi = glb_bounds(GODOT / "models" / f"person{'_b' if p['look'] == 'b' else ''}_{p['mood']}.glb")
    c, s = math.cos(p["turn"]), math.sin(p["turn"])
    xs, ys = zip(*[(x * c + z * s, x * s - z * c) for x in (lo[0], hi[0]) for z in (lo[2], hi[2])])
    return [round(float(v), 3) for v in (p["at"][0] + min(xs), p["at"][1] + min(ys), p["at"][0] + max(xs), p["at"][1] + max(ys))], round(float(hi[1] - lo[1]), 3)


def _gaps(rect, boxes):
    """How far this rect is from each box in meters, -1 where they overlap."""
    dx = np.maximum(boxes[:, 0] - rect[2], rect[0] - boxes[:, 2])
    dy = np.maximum(boxes[:, 1] - rect[3], rect[1] - boxes[:, 3])
    return np.where((dx < 0) & (dy < 0), -1.0, np.hypot(np.maximum(dx, 0), np.maximum(dy, 0)))


def place_people(grid, furniture, decor, home):
    """One person per room the PEOPLE table names, clear of Belfy's nest, facing the middle of the room's furniture, cutting no floor off.
    Each side of their turned pose is flush (under one grid step) against a wall or piece, or PERSON_CLEAR from it, and Belfy's width from a solid one, so no notch she can poke into but not pass.
    Standing free beats standing flush, then the widest gap wins. A person with no such spot is left out."""
    blocked = ~grid["walk"] | _fill(grid["shape"], [p["cells"] for p in furniture] + [d["cells"] for d in decor if d["type"] in LOOSE_DECOR])
    boxes = np.array(home["walls"] + [p["rect"] for p in home["furniture"]], dtype=float)
    solid = np.array([True] * len(home["walls"]) + homes.solid(home))
    nest = np.array(home["nest"])
    room_of = {}
    for k, r in enumerate(grid["rooms"]):
        room_of.setdefault(r["type"], []).append(k)
    people, used, dropped = [], set(), 0
    for want, look, mood in PEOPLE:
        ks = [k for t in ((want,) if isinstance(want, str) else want) for k in room_of.get(t, []) if k not in used]
        if not ks:
            continue
        k = max(ks, key=lambda k: grid["rooms"][k]["mask"].sum())
        used.add(k)
        room = grid["rooms"][k]["mask"]
        cells = np.argwhere(room)
        at = (cells + 0.5) * STEP
        mine = [_centre(p["cells"]) for p in furniture if p["room"] == k and not p.get("mounted")]
        centre = np.mean(mine, axis=0) if mine else cells.mean(0) * STEP
        cut = _cut_off(grid, blocked)
        options = []
        for spot in at[(np.hypot(*(at - nest).T) >= BELFY_GAP) & (np.hypot(*(at - centre).T) > 0.3)]:
            turn = math.atan2(centre[0] - spot[0], -(centre[1] - spot[1]))
            person = {"room": k, "look": look, "mood": mood, "pose": "stand", "at": [round(float(v), 3) for v in spot], "turn": round(turn, 3)}
            gap = _gaps(person_box(person)[0], boxes)
            flush = (gap >= 0) & (gap < STEP)
            if (gap < 0).any() or (~flush & (gap < PERSON_CLEAR)).any() or (~flush & solid & (gap < 2 * E.RADIUS)).any():
                continue
            person["clear"] = round(float(min(gap[~flush].min(initial=2.0), 2.0)), 3)
            options.append((not flush.any(), person))
        for _, person in sorted(options, key=lambda o: (o[0], o[1]["clear"]), reverse=True):
            rect = person_box(person)[0]
            box = np.zeros(grid["shape"], bool)
            box[_cover(rect)] = True
            if not (_cut_off(grid, blocked | box) & ~cut).any():
                people.append(person)
                boxes, solid = np.vstack([boxes, rect]), np.append(solid, True)
                break
        else:
            dropped += 1
    return people, dropped


def python_home(grid, furniture, decor, seed):
    """The home dict homes.py makes, so homes.boxes, homes.problems and the flight scripts read it as is: everything not floor is a wall box."""
    nx, ny = grid["shape"]
    return {"seed": seed, "level": 0, "size": [round(nx * STEP, 4), round(ny * STEP, 4)],
            "walls": [_m(r) for r in _rects(~grid["walk"])],
            "rooms": [_m(r) for room in grid["rooms"] for r in _rects(room["mask"])],
            "doors": [_m(r) for d in grid["doors"] for r in _rects(d["mask"])],
            "furniture": [{"type": p["type"], "rect": p["rect"], "wall": p["wall"], "level": 0, "height": round(p["lift"] + p["height"], 3), "underside": p["lift"]} for p in furniture]
            + [{"type": d["type"], "rect": d["rect"], "wall": "S", "level": 0, "height": d["height"]} for d in decor if d["type"] in LOOSE_DECOR],
            "decor": [{"type": d["type"], "on": d["on"], "height": d["height"], "level": 0} for d in decor if "on" in d],
            "start": [0.0, 0.0], "nest": [0.0, 0.0]}


def pick_nest(grid, home, keep):
    """The charger spot: in the living room, NEST_INSET from a wall, off every door's clear box, as far from furniture as can be."""
    room = next(r["mask"] for r in grid["rooms"] if r["type"] == "LIVING_ROOM")
    wall_d = _distance(~grid["walk"], 1.0)
    pieces = _distance(_fill(grid["shape"], [[_cells(v) for v in p["rect"]] for p in home["furniture"]]), 3.0)
    px, py = np.meshgrid(*((np.arange(n) + 0.5) * STEP for n in grid["shape"]), indexing="ij")
    flyable = E.legal_points(px, py, homes.boxes(home), tuple(home["size"]))
    ok = room & ~keep & flyable & (wall_d >= NEST_INSET[0]) & (wall_d <= NEST_INSET[1])
    cells = np.argwhere(ok)
    best = cells[int(np.argmax(pieces[ok]))]
    return [round(float(v), 3) for v in (best + 0.5) * STEP]


def flight_map(home):
    return E.path_distance_map(np.array(home["nest"]), homes.boxes(home), tuple(home["size"]))


def starts(home, n=SCORE_TRIPS):
    """n start spots for scoring, spread evenly by walking distance from the nest, all at least APART of walking away. The farthest is first."""
    d, rep = flight_map(home)
    ok = np.isfinite(d) & (d >= E.APART)
    order = np.argsort(-d[ok])
    picks = order[np.linspace(0, len(order) - 1, n).round().astype(int)]
    return [[round(float(v), 3) for v in rep[ok][i]] for i in picks]


def build(plan_path):
    """Everything for one plan: the Godot house, the Python home and what changed on the way."""
    plan = load_plan(plan_path)
    grid = raster(plan)
    furniture, decor, keep, left = furnish(grid)
    home = python_home(grid, furniture, decor, int(plan["site"]))
    home["nest"] = pick_nest(grid, home, keep)
    people, dropped = place_people(grid, furniture, decor, home)
    home["furniture"] += [{"type": "person", "rect": rect, "wall": "S", "level": 0, "height": height} for rect, height in map(person_box, people)]
    home["start"] = starts(home, 1)[0]
    shell = grid["shell"] & ~np.any([w["mask"] for w in grid["windows"]] or [np.zeros(grid["shape"], bool)], axis=0)
    walls = [[*_m(r), RAILING] for r in _rects(shell & grid["railing"])] + [[*_m(r), CEILING] for r in _rects(shell & ~grid["railing"])]
    house = {"name": plan["name"], "credits": plan["credits"], "site": plan["site"], "apartment": plan["apartment"],
             "turn_deg": round(grid["turn"], 3), "off_axis_deg": round(grid["off_axis"], 3), "size": home["size"], "ceiling": CEILING,
             "rooms": [{"type": r["type"], "plan_area": round(r["plan_area"], 3), "rects": [_m(x) for x in _rects(r["mask"])]} for r in grid["rooms"]],
             "doors": [{"height": d["height"], "rects": [_m(x) for x in _rects(d["mask"])]} for d in grid["doors"]],
             "windows": [{"sill": w["sill"], "top": w["top"], "rects": [_m(x) for x in _rects(w["mask"])]} for w in grid["windows"]],
             "walls": walls,
             "furniture": [{k: v for k, v in p.items() if k != "cells"} for p in furniture],
             "decor": [{k: v for k, v in d.items() if k != "cells"} for d in decor],
             "left_out": left, "people": people, "people_left_out": dropped, "nest": home["nest"], "start": home["start"],
             "boxes": homes.boxes(home).tolist(), "near": starts(home)[-1]}
    return house, home, grid


def checks(house, home, grid):
    """The automatic checks for any imported home, as rows of (name, measured, ok)."""
    rows = []
    plan_area = sum(r["plan_area"] for r in house["rooms"])
    floor_area = sum((x[2] - x[0]) * (x[3] - x[1]) for r in house["rooms"] for x in r["rects"])
    change = abs(floor_area - plan_area) / plan_area
    rows.append(("floor area within 2% of the plan", f"{floor_area:.2f} vs {plan_area:.2f} m2 ({change:.2%}), walls off axis up to {house['off_axis_deg']:.2f} deg" + ("" if house["off_axis_deg"] <= SNAP_DEG else f", over {SNAP_DEG} deg so the 5 cm grid approximates them"), change <= 0.02))
    hits = [(a["type"], b["type"]) for n, a in enumerate(house["furniture"]) for b in house["furniture"][n + 1:]
            if homes._overlap(a["rect"], b["rect"]) and min(a["lift"] + a["height"], b["lift"] + b["height"]) > max(a["lift"], b["lift"])]
    rows.append(("no furniture overlaps", f"{len(hits)} overlapping pairs {hits}", not hits))
    walk = grid["walk"]
    outside = [p["type"] for p in house["furniture"] if not walk[tuple(slice(_cells(p["rect"][k]), _cells(p["rect"][k + 2])) for k in (0, 1))].all()]
    outside += [d["type"] for d in house["decor"] if "rect" in d and not walk[tuple(slice(_cells(d["rect"][k]), _cells(d["rect"][k + 2])) for k in (0, 1))].all()]
    rows.append(("nothing outside the floor plan", f"{len(outside)} outside {outside}", not outside))
    keep = door_keepout(grid["doors"], grid["shape"])
    near = [p for p in house["furniture"] if keep[tuple(slice(_cells(p["rect"][k]), _cells(p["rect"][k + 2])) for k in (0, 1))].any()]
    placed, plan = [p["type"] for p in near if not p.get("plan")], [p["type"] for p in near if p.get("plan")]
    rows.append((f"{DOOR_CLEAR} m clear in front of every door", f"{len(placed)} placed pieces in a door's clear box {placed}; the plan's own fixtures there, left where the plan has them: {plan}", not placed))
    feet = [p for p in house["people"] if p["clear"] < PERSON_CLEAR]
    rows.append(("people stand clear of walls and furniture", f"closest gap round a pose, flush sides aside, {min((p['clear'] for p in house['people']), default=0):.2f} m, need {PERSON_CLEAR}; {house['people_left_out']} left out for want of a spot with no notch narrower than Belfy", bool(house["people"]) and not feet))
    free = E.free_grid(homes.boxes(home), tuple(home["size"]))
    axes = E._axes(tuple(home["size"]))
    gx, gy = np.meshgrid(*axes, indexing="ij")
    reached = homes._flood(free, *np.unravel_index(np.argmin(np.where(free, np.hypot(gx - home["nest"][0], gy - home["nest"][1]), np.inf)), free.shape))
    ci, cj = np.clip((gx / STEP).astype(int), 0, grid["shape"][0] - 1), np.clip((gy / STEP).astype(int), 0, grid["shape"][1] - 1)
    shares = {}
    for k, room in enumerate(grid["rooms"]):
        inside = free & room["mask"][ci, cj]
        shares[f"{k}:{room['type']}"] = (reached & inside).sum() / max(inside.sum(), 1)
    low = {k: f"{v:.1%}" for k, v in shares.items() if v < REACH_SHARE}
    rows.append((f"Belfy reaches {REACH_SHARE:.0%} of every room's open floor at {homes.HOLD_HEIGHT} m", f"lowest {min(shares.values()):.1%}, under the bar {low}", not low))
    try:
        env = E.BlankRoomEnv(held_out=True, senses="v2", homes=[{"seed": home["seed"], "size": home["size"], "boxes": homes.boxes(home).tolist(), "nest": home["nest"]}])
        env.reset(seed=home["seed"])
        for _ in range(20):
            env.step(E.FORWARD)
        rows.append(("Belfy's Python sim home loads and flies", f"{len(homes.boxes(home))} boxes, 20 steps flown", True))
    except Exception as err:
        rows.append(("Belfy's Python sim home loads and flies", f"{type(err).__name__}: {err}", False))
    return rows


def write_godot(house, path):
    pathlib.Path(path).write_text(json.dumps(house, separators=(",", ":")) + "\n", encoding="utf-8", newline="\n")


def plans():
    return sorted(PLANS.glob("*.json"))


def godot_fixture(plan_path):
    return GODOT / "fixtures" / f"real_{pathlib.Path(plan_path).stem}.json"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--plan", action="append")
    args = ap.parse_args()
    for plan_path in args.plan or plans():
        house, home, grid = build(plan_path)
        write_godot(house, godot_fixture(plan_path))
        print(f"{house['name']}: turned {house['turn_deg']:.2f} deg, wrote {godot_fixture(plan_path)}")
        print("  no room for:", ", ".join(f"{p['type']} ({house['rooms'][p['room']]['type'].lower()})" for p in house["left_out"]))
        for name, got, ok in checks(house, home, grid):
            print(f"  {'PASS' if ok else 'FAIL'}  {name}: {got}")


if __name__ == "__main__":
    main()
