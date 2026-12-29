"""Turns a real apartment's saved trip (sim/python/film_trip.py --plan) into the same words a homes.py trip uses, so film.py builds both one way. Plain Python, no Blender."""

LOW_WALL, SHELL, STRIP, PANE = 0.45, 0.35, 0.06, 0.02


def floor_plan_credit(trip):
    """One short line for a film's end card, or "" when nobody has to be thanked. The full credit with its links is in the film's proof card."""
    return "Floor plan: Swiss Dwellings v3.0.0 by Matthias Standfest and others, Archilyse AG, CC BY 4.0, doi.org/10.5281/zenodo.7788422, changed by us" * ("credits" in trip.get("real", {}))


def span(p):
    """How high a piece starts and ends above the floor. A real apartment saves its lift and its own height, homes.py saves its underside and its top."""
    low = p.get("lift", p.get("underside", 0))
    return low, p["height"] + (low if "lift" in p else 0)


def split(rects, cut):
    """The rects in two lists: the parts inside the cut, and the rest."""
    inside, rest = [], []
    for x0, y0, x1, y1 in rects:
        a, b, c, d = max(x0, cut[0]), max(y0, cut[1]), min(x1, cut[2]), min(y1, cut[3])
        if a >= c or b >= d:
            rest.append([x0, y0, x1, y1])
            continue
        inside.append([a, b, c, d])
        rest += [r for r in ([x0, y0, a, y1], [c, y0, x1, y1], [a, y0, c, b], [a, d, c, y1]) if r[2] - r[0] > 1e-6 and r[3] - r[1] > 1e-6]
    return inside, rest


def near_and_far(rect, floors):
    """The parts of a wall right in front of a floor, on the side the camera looks from, and the parts that can stay tall."""
    near, far = [], [rect]
    for x0, y0, x1, _ in floors:
        inside, far = split(far, [x0, y0 - SHELL, x1, y0])
        near += inside
    return near, far


def outer_strip(wall, window):
    """The map leaves a 5 cm strip of wall outside some windows, as wide as the window. It is part of the window's own hole, or no light would come in."""
    return any(wall[i] == window[i] and wall[i + 2] == window[i + 2] and wall[j + 2] - wall[j] < STRIP and (wall[j] == window[j + 2] or wall[j + 2] == window[j]) for i, j in ((0, 1), (1, 0)))


def pane(rect):
    """A thin sheet of glass in the middle of a window's hole."""
    x0, y0, x1, y1 = rect
    x, y, half = (x0 + x1) / 2, (y0 + y1) / 2, PANE / 2
    return [x0, y - half, x1, y + half] if x1 - x0 > y1 - y0 else [x - half, y0, x + half, y1]


def as_home(trip, view="above"):
    """From above, the walls on the camera's side are cut low. Inside, every wall is whole and every room but a balcony has a ceiling."""
    if "real" not in trip:
        tall = max(high for *_, high in trip["shell"])
        return trip if view == "above" else {**trip, "shell": [[*rect, tall] for *rect, _ in trip["shell"]], "ceilings": [[*r, tall] for r in trip["rooms"] + trip["doors"]]}
    house = trip["real"]
    rooms = [r for room in house["rooms"] for r in room["rects"]]
    doors = [(r, d["height"]) for d in house["doors"] for r in d["rects"]]
    floors, tall = rooms + [r for r, _ in doors], house["ceiling"]
    strips = [(wall[:4], w["sill"], w["top"], False) for wall in house["walls"] for w in house["windows"] if any(outer_strip(wall, r) for r in w["rects"])]
    openings = [(r, 0, high, False) for r, high in doors] + [(r, w["sill"], w["top"], True) for w in house["windows"] for r in w["rects"]] + strips
    ceilings = [] if view == "above" else [[*r, tall] for r in [r for room in house["rooms"] if room["type"] != "BALCONY" for r in room["rects"]] + [r for r, _ in doors]]
    cut = near_and_far if view == "above" else lambda rect, _: ([], [rect])
    shell, glass = [], []
    for *rect, high in (w for w in house["walls"] if w[:4] not in [s[0] for s in strips]):
        near, far = cut(rect, floors)
        shell += [[*r, min(high, LOW_WALL), 0] for r in near] + [[*r, high, 0] for r in far]
    for rect, low, high, clear in openings:
        near, far = cut(rect, floors)
        shell += [[*r, min(low, LOW_WALL), 0] for r in near if low] + [[*r, low, 0] for r in far if low] + [[*r, tall, high] for r in far]
        glass += [[*pane(r), high, low] for r in far if clear]
    people = trip.get("people") or house["people"]
    boxes = trip["boxes"][len(trip["boxes"]) - len(people):]
    return {**trip, "rooms": rooms, "room_of": [i for i, room in enumerate(house["rooms"]) for _ in room["rects"]], "doors": [r for r, _ in doors], "shell": shell, "glass": glass, "ceilings": ceilings, "furniture": house["furniture"], "decor": house["decor"],
            "people": [{**p, "lift": p.get("lift", 0), "rect": box} for p, box in zip(people, boxes, strict=True)]}
