"""Turns a real apartment's saved trip (sim/python/film_trip.py --plan) into the same words a homes.py trip uses, so film.py builds both one way. Plain Python, no Blender."""
LOW_WALL, SHELL = 0.45, 0.35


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


def as_home(trip):
    if "real" not in trip:
        return trip
    house = trip["real"]
    rooms = [r for room in house["rooms"] for r in room["rects"]]
    doors = [(r, d["height"]) for d in house["doors"] for r in d["rects"]]
    floors, tall = rooms + [r for r, _ in doors], house["ceiling"]
    openings = [(r, 0, high, False) for r, high in doors] + [(r, w["sill"], w["top"], True) for w in house["windows"] for r in w["rects"]]
    shell, glass = [], []
    for *rect, high in house["walls"]:
        near, far = near_and_far(rect, floors)
        shell += [[*r, min(high, LOW_WALL), 0] for r in near] + [[*r, high, 0] for r in far]
    for rect, low, high, pane in openings:
        near, far = near_and_far(rect, floors)
        shell += [[*r, min(low, LOW_WALL), 0] for r in near if low] + [[*r, low, 0] for r in far if low] + [[*r, tall, high] for r in far]
        glass += [[*r, high, low] for r in far if pane]
    people = house["people"]
    boxes = trip["boxes"][len(trip["boxes"]) - len(people):]
    return {**trip, "rooms": rooms, "room_of": [i for i, room in enumerate(house["rooms"]) for _ in room["rects"]], "doors": [r for r, _ in doors], "shell": shell, "glass": glass, "furniture": house["furniture"], "decor": house["decor"],
            "people": [{**p, "lift": 0, "rect": box} for p, box in zip(people, boxes, strict=True)]}
