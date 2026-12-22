import math

import numpy as np

import belfy_env as E
import homes

FOOT = {"stand": (-0.31, -0.16, 0.31, 0.16), "sit": (-0.29, -0.29, 0.29, 0.60)}
FACING = {"N": 0.0, "E": -math.pi / 2, "S": math.pi, "W": math.pi / 2}
INWARD = {"N": (0, -1), "S": (0, 1), "E": (-1, 0), "W": (1, 0)}
SEAT_IN, SEAT_LIFT = 0.75, 0.15
FLUSH = 0.05
ROOMY = 2 * E.RADIUS + 0.2
CLEAR = 1.0
STEP = 0.05
TRIES = 40


def _box(pose, at, turn):
    x0, z0, x1, z1 = FOOT[pose]
    c, s = math.cos(turn), math.sin(turn)
    xs, ys = zip(*[(x * c + z * s, x * s - z * c) for x in (x0, x1) for z in (z0, z1)])
    return [round(at[0] + min(xs), 6), round(at[1] + min(ys), 6), round(at[0] + max(xs), 6), round(at[1] + max(ys), 6)]


def _gaps(rect, boxes):
    dx = np.maximum(boxes[:, 0] - rect[2], rect[0] - boxes[:, 2])
    dy = np.maximum(boxes[:, 1] - rect[3], rect[1] - boxes[:, 3])
    return np.where((dx < 0) & (dy < 0), -1.0, np.hypot(np.maximum(dx, 0), np.maximum(dy, 0)))


def _to_point(rect, p):
    return math.hypot(max(rect[0] - p[0], 0, p[0] - rect[2]), max(rect[1] - p[1], 0, p[1] - rect[3]))


def _inside(rect, room):
    return room[0] <= rect[0] and room[1] <= rect[1] and rect[2] <= room[2] and rect[3] <= room[3]


def _facing(at, toward):
    d = np.subtract(toward, at)
    wall = ("W" if d[0] > 0 else "E") if abs(d[0]) >= abs(d[1]) else ("S" if d[1] > 0 else "N")
    return FACING[wall]


def _fits(home, rect, room, host=None):
    w, h = home["size"]
    edges = [[-1, -1, 0, h + 1], [w, -1, w + 1, h + 1], [-1, -1, w + 1, 0], [-1, h, w + 1, h + 1]]
    solid = home["walls"] + [f["rect"] for f, hard in zip(home["furniture"], homes.solid(home)) if hard and f["rect"] != host]
    solid += [p["rect"] for p in home.get("people", [])] + edges
    soft = [f["rect"] for f in home["furniture"] if f["rect"] != host] + home["doors"]
    if not _inside(rect, room) or (len(soft) and (_gaps(rect, np.array(soft, float)) < 0).any()):
        return None
    if min(_to_point(rect, home["nest"]), _to_point(rect, home["start"])) < CLEAR:
        return None
    gap = _gaps(rect, np.array(solid, float))
    if ((gap >= FLUSH) & (gap < ROOMY - 1e-9)).any() or (gap < 0).any():
        return None
    return float(gap[gap >= FLUSH].min(initial=9.0))


def _seats(home, k, room):
    for i, f in enumerate(home["furniture"]):
        if f["type"] == "bed" and _inside(f["rect"], room):
            mid = np.add(f["rect"][:2], f["rect"][2:]) / 2
            at = [round(float(v), 6) for v in mid + SEAT_IN * np.array(INWARD[f["wall"]])]
            turn = FACING[f["wall"]]
            rect = _box("sit", at, turn)
            if _fits(home, rect, room, host=f["rect"]) is not None:
                yield {"pose": "sit", "at": at, "turn": turn, "lift": SEAT_LIFT, "rect": rect, "room": k, "on": i}


def _stands(home, k, room):
    mine = [np.add(f["rect"][:2], f["rect"][2:]) / 2 for f in home["furniture"] if _inside(f["rect"], room)]
    middle = np.mean(mine, axis=0) if mine else np.add(room[:2], room[2:]) / 2
    spots = []
    for x in np.arange(room[0] + STEP / 2, room[2], STEP):
        for y in np.arange(room[1] + STEP / 2, room[3], STEP):
            at = [round(float(x), 6), round(float(y), 6)]
            turn = _facing(at, middle)
            rect = _box("stand", at, turn)
            room_left = _fits(home, rect, room)
            if room_left is not None:
                spots.append((-room_left, at[0], at[1], {"pose": "stand", "at": at, "turn": turn, "lift": 0.0, "rect": rect, "room": k}))
    for *_, person in sorted(spots, key=lambda s: s[:3])[:TRIES]:
        yield person


def _order(home):
    rooms = home["rooms"]

    def holding(p):
        return [k for k, r in enumerate(rooms) if r[0] <= p[0] <= r[2] and r[1] <= p[1] <= r[3]]

    first = holding(home["start"])[:1] + holding(home["nest"])[:1]
    return list(dict.fromkeys(first + list(range(len(rooms)))))


def add(home, n):
    if n <= 0:
        return home
    made = {**home, "people": []}
    for k in _order(home):
        if len(made["people"]) == n:
            break
        room = home["rooms"][k]
        poses = (_stands, _seats) if len(made["people"]) % 2 == 0 else (_seats, _stands)
        for pick in poses:
            person = next((p for p in pick(made, k, room) if not homes.problems({**made, "people": [*made["people"], p]})), None)
            if person:
                made = {**made, "people": [*made["people"], person]}
                break
    return made
