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
SPEED = (0.5, 1.4)
WAIT = (2.0, 10.0)
PATIENCE = 3.0
SPACE = 0.45
LOOP = 3
WIDE = 2.0
HALF = FOOT["stand"][2]
APART = 1e-6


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


def _blocks(home):
    w, h = home["size"]
    edges = [[-1, -1, 0, h + 1], [w, -1, w + 1, h + 1], [-1, -1, w + 1, 0], [-1, h, w + 1, h + 1]]
    return np.array(home["walls"] + [f["rect"] for f in home["furniture"]] + edges, float)


def _room_left(xs, ys, blocks):
    left = np.full(np.broadcast(xs, ys).shape, np.inf)
    for x0, y0, x1, y1 in blocks:
        dx, dy = np.maximum(x0 - xs, xs - x1) - HALF, np.maximum(y0 - ys, ys - y1) - HALF
        left = np.minimum(left, np.where((dx < 0) & (dy < 0), np.maximum(dx, dy), np.hypot(np.maximum(dx, 0), np.maximum(dy, 0))))
    return left


def _stop(home, room, left, xs, ys):
    if min(room[2] - room[0], room[3] - room[1]) < WIDE:
        return None
    gx, gy = xs[:, None], ys[None, :]
    ok = (gx - HALF >= room[0]) & (gx + HALF <= room[2]) & (gy - HALF >= room[1]) & (gy + HALF <= room[3]) & (left > APART)
    for p in (home["start"], home["nest"]):
        ok &= np.hypot(np.maximum(np.abs(gx - p[0]) - HALF, 0), np.maximum(np.abs(gy - p[1]) - HALF, 0)) >= CLEAR
    if not ok.any():
        return None
    return np.unravel_index(np.argmax(np.where(ok, left, -np.inf)), ok.shape)


def _steps_to(free, goal):
    d = np.full(free.shape, -1)
    d[goal] = 0
    edge, k = np.zeros_like(free), 0
    edge[goal] = True
    while edge.any():
        k += 1
        grown = np.zeros_like(free)
        grown[1:] |= edge[:-1]
        grown[:-1] |= edge[1:]
        grown[:, 1:] |= edge[:, :-1]
        grown[:, :-1] |= edge[:, 1:]
        edge = grown & free & (d < 0)
        d[edge] = k
    return d


def _clear(p, qs, blocks):
    d = qs - p
    d = np.where(np.abs(d) < 1e-9, 1e-9, d)[:, None, :]
    t1, t2 = (blocks[:, :2] - HALF - APART - p) / d, (blocks[:, 2:] + HALF + APART - p) / d
    near, far = np.minimum(t1, t2).max(axis=2), np.maximum(t1, t2).min(axis=2)
    return ~((near <= far) & (far >= 0) & (near <= 1)).any(axis=1)


def _way(start, field, xs, ys, blocks):
    if field[start] < 0:
        raise ValueError("a walker cannot get from one stop to the next")
    cells = [start]
    while field[cells[-1]] > 0:
        i, j = cells[-1]
        cells.append(next((a, b) for a, b in ((i - 1, j), (i + 1, j), (i, j - 1), (i, j + 1))
                          if 0 <= a < len(xs) and 0 <= b < len(ys) and field[a, b] == field[i, j] - 1))
    pts = np.array([[xs[a], ys[b]] for a, b in cells])
    keep = [0]
    while keep[-1] < len(pts) - 1:
        i = keep[-1]
        keep.append(i + 1 + int(np.flatnonzero(_clear(pts[i], pts[i + 1:], blocks)).max()))
    return [[float(x), float(y)] for x, y in pts[keep]]


def walkers(home, n):
    if n <= 0:
        return home
    rng = np.random.default_rng(home["seed"])
    xs, ys = (np.round(np.arange(round(s / STEP) + 1) * STEP, 6) for s in home["size"])
    blocks = _blocks(home)
    left = _room_left(xs[:, None], ys[None, :], blocks)
    spots = {k: s for k in _order(home) if (s := _stop(home, home["rooms"][k], left, xs, ys)) is not None}
    fields = {k: _steps_to(left > APART, s) for k, s in spots.items()}
    spots = {k: spots[k] for k in max(([a for a in spots if fields[b][spots[a]] >= 0] for b in spots), key=len, default=[])}
    if len(spots) < 2:
        return home
    made = []
    for k in list(spots)[:n]:
        loop = [k, *rng.permutation([m for m in spots if m != k])[:LOOP - 1].tolist()]
        route, stops = [], []
        for a, b in zip(loop, loop[1:] + loop[:1]):
            stops.append(len(route))
            route += _way(spots[a], fields[b], xs, ys, blocks)[:-1]
        speed, waits = rng.uniform(*SPEED), rng.uniform(*WAIT, size=len(loop))
        turn = _facing(route[0], route[1])
        made.append({"pose": "stand", "at": route[0], "turn": turn, "lift": 0.0, "rect": _box("stand", route[0], turn), "room": k,
                     "route": route, "stops": stops, "waits": [round(float(w), 3) for w in waits], "speed": round(float(speed), 3)})
    return {**home, "people": made}


def _next(p, state, dt):
    leg, along, hold, way = state
    if hold > 0:
        return leg, along, hold - 1, way
    route, go = p["route"], p["speed"] * dt
    n = len(route)
    while True:
        length = math.dist(route[leg], route[(leg + 1) % n])
        left = length - along if way > 0 else along
        if go < left:
            return leg, along + way * go, 0, way
        go -= left
        node = (leg + 1) % n if way > 0 else leg
        leg = node if way > 0 else (leg - 1) % n
        along = 0.0 if way > 0 else math.dist(route[leg], route[node])
        if node in p["stops"]:
            return leg, along, round(p["waits"][p["stops"].index(node)] / dt), way


def _where(p, state):
    leg, along, _, way = state
    a, b = np.array(p["route"][leg]), np.array(p["route"][(leg + 1) % len(p["route"])])
    at = a + (b - a) * along / np.linalg.norm(b - a)
    return [float(at[0]), float(at[1])], _facing(a, b) if way > 0 else _facing(b, a)


def _back(p, state):
    leg, along, hold, way = state
    route = p["route"]
    length = math.dist(route[leg], route[(leg + 1) % len(route)])
    if way > 0 and along == 0:
        leg = (leg - 1) % len(route)
        along = math.dist(route[leg], route[(leg + 1) % len(route)])
    elif way < 0 and along >= length:
        leg, along = (leg + 1) % len(route), 0.0
    return leg, along, hold, -way


def _crowds(rect, her, now, others, apart):
    gap = _to_point(rect, her)
    return (gap < E.RADIUS + SPACE and gap < now) or bool((_gaps(rect, others) < apart).any())


class Crowd:
    """Everyone in the house, moved one step at a time. They always make way for Belfy. They make way for each other only with make_way=True:
    without it two walkers pass through each other, and every score saved before the home day was flown that way."""

    def __init__(self, crowd, dt, make_way=False):
        self.people, self.dt, self.make_way = crowd, dt, make_way
        self.state = [(0, 0.0, round(p["waits"][0] / dt), 1) if "route" in p else None for p in crowd]
        self.rects = np.array([p["rect"] for p in crowd], float).reshape(-1, 4)
        self.vel = np.zeros((len(crowd), 2))
        self.poses = [[*p["at"], p["turn"]] for p in crowd]
        self.blocked = [0] * len(crowd)

    def where(self):
        return [list(p) for p in self.poses]

    def step(self, her):
        for i, (p, state) in enumerate(zip(self.people, self.state)):
            self.vel[i] = 0.0
            if state is None:
                continue
            ahead = _next(p, state, self.dt)
            at, turn = _where(p, ahead)
            others = np.delete(self.rects, i, 0) if self.make_way else self.rects[:0]
            near = _to_point(self.rects[i], her), others, np.minimum(_gaps(self.rects[i], others), SPACE)
            if _crowds(_box("stand", at, turn), her, *near) and not _crowds(_box("stand", at, self.poses[i][2]), her, *near):
                turn = self.poses[i][2]
            rect = _box("stand", at, turn)
            if at != self.poses[i][:2] and _crowds(rect, her, *near):
                self.blocked[i] += 1
                if self.blocked[i] >= round(PATIENCE / self.dt):
                    self.state[i], self.blocked[i] = _back(p, state), 0
                continue
            self.vel[i] = np.subtract(at, self.poses[i][:2]) / self.dt
            self.state[i], self.rects[i], self.poses[i], self.blocked[i] = ahead, rect, [*at, turn], 0
