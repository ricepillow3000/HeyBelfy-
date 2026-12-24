"""Many Belfys at once, each in her own home, flown by fast.py's own step(). It also knows the way to every room she hasn't been in.

A room counts once her whole body is in it: her middle is in the room and every doorway is a body radius away. The two hallway pieces of a level 9 home are one room.
She decides once every HOLD looks and keeps that move in between, so one decision lasts 1.2 s and sees all 4 looks since the last one.
Her body: the middle one from body.json, or one drawn for each trip from its guess ranges like the race does. power is how hard she flaps, 0.6 like her chip or up to 1, all of it.
The air blows the same everywhere, even through walls, and sways like the simulator's. Here it also turns all the way around once in 1 to 5 minutes, a guess, so nobody rides one wind all trip.
Her sensors read like the real chip. Every trip draws its own light, paint and chip from their own dice, so they're the same whoever flies.
way is how far she has to fly (m), around furniture and through doors, to have her whole body in a room. Squeezing along a wall counts as longer.
Nothing here is cached: numba keeps the old fast.py inside a cached function when fast.py changes."""
import math
import pathlib
import sys
import tempfile
from typing import NamedTuple

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "brain_race"), str(HERE.parent / "real_body"), str(HERE.parents[1] / "python")]

import body
import fast
import homes
import judge
import numpy as np
from numba import njit
from real_body import BODY_R, NOMINAL, TICK, Chip, chip, new_nose, shaken

PRACTICE, SCORES, LEVELS = range(46_500, 48_000), range(48_000, 50_000), (7, 8, 9)
HOLD, LOOKS, TOLD, HIT = 4, 40, 48, 1.0
CELL, FAR, SPOTS = 0.05, 1e6, (6, 16, 32)
DOORS = (0.71, 0.80, 0.90)
AS_BUILT = NOMINAL.thrust
AROUND_S = (60, 300)
BODY_ROW = len(NOMINAL) + len(fast.Trouble()) + len(Chip())
ROW = BODY_ROW + len(fast.sensor.Chip._fields) + len(fast.SENSOR)


class Town(NamedTuple):
    """Every home, packed side by side so numba can fly them. way holds each room's map of mm to go, one after another, and first says where each begins."""
    size: np.ndarray
    boxes: np.ndarray
    n_boxes: np.ndarray
    n_walls: np.ndarray
    rects: np.ndarray
    rect_room: np.ndarray
    doors: np.ndarray
    n_rooms: np.ndarray
    grid: np.ndarray
    way: np.ndarray
    first: np.ndarray


def legal(seeds):
    for seed in seeds:
        if seed not in PRACTICE and seed not in SCORES:
            raise SystemExit(f"home {seed} isn't mine: I practise on {PRACTICE[0]} to {PRACTICE[-1]} and score on {SCORES[0]} to {SCORES[-1]}")


@njit()
def space(x, y, size, boxes):
    near = min(x, y, size[0] - x, size[1] - y)
    for box in boxes:
        near = min(near, fast.gap(x, y, box))
    return near


@njit()
def fits_in(x, y, size, boxes):
    """Whether her body fits anywhere in the square around x, y. No spot is further than half a diagonal from its middle. If that can't settle it, the square is cut into smaller ones, down to 3 mm, and what's still open then counts as a yes."""
    for parts in (1, 2, 4, 8, 16):
        most = -np.inf
        for a in range(parts):
            for b in range(parts):
                most = max(most, space(x + ((a + 0.5) / parts - 0.5) * CELL, y + ((b + 0.5) / parts - 0.5) * CELL, size, boxes))
        if most >= BODY_R:
            return True
        if most < BODY_R - CELL * math.sqrt(2) / 2 / parts:
            return False
    return True


@njit()
def clearance(nx, ny, size, boxes):
    """How much space every square's middle has, and minus infinity where she fits nowhere in it."""
    room = np.empty((nx, ny))
    for i in range(nx):
        for j in range(ny):
            x, y = (i + 0.5) * CELL, (j + 0.5) * CELL
            room[i, j] = space(x, y, size, boxes) if fits_in(x, y, size, boxes) else -np.inf
    return room


@njit()
def ways(room, goal):
    """How far every spot is from the goal, by sweeping the floor in all four directions until nothing gets shorter."""
    nx, ny = room.shape
    way = np.where(goal, 0.0, FAR)
    moved = True
    while moved:
        moved = False
        for turn in range(4):
            for a in range(nx):
                i = a if turn < 2 else nx - 1 - a
                for b in range(ny):
                    j = b if turn % 2 else ny - 1 - b
                    if room[i, j] == -np.inf or goal[i, j]:
                        continue
                    pace = CELL * (1 + 2 * min(max((BODY_R + 0.15 - room[i, j]) / 0.15, 0.0), 1.2))
                    p = min(way[i - 1, j] if i else FAR, way[i + 1, j] if i < nx - 1 else FAR)
                    q = min(way[i, j - 1] if j else FAR, way[i, j + 1] if j < ny - 1 else FAR)
                    here = min(p, q) + pace if abs(p - q) >= pace else (p + q + math.sqrt(2 * pace * pace - (p - q) ** 2)) / 2
                    if here < way[i, j] - 1e-4:
                        way[i, j], moved = here, True
    return way


def rooms_of(home):
    names = [0, 1, 2, 1, 3] if home["level"] == homes.THIRD else range(len(home["rooms"]))
    return np.array(home["rooms"], float), np.array(names)


@njit()
def whole_in(x, y, rects, rect_room, doors, r):
    """The room her whole body is in, or -1 while any of it is in a doorway."""
    for door in doors:
        if door[2] > 0 and fast.gap(x, y, door) < r - 0.001:
            return -1
    for k in range(len(rects)):
        if rect_room[k] >= 0 and fast.gap(x, y, rects[k]) == 0:
            return rect_room[k]
    return -1


@njit()
def goal_of(room, k, rects, rect_room, doors):
    goal = np.zeros(room.shape, np.bool_)
    for i in range(room.shape[0]):
        for j in range(room.shape[1]):
            goal[i, j] = room[i, j] >= BODY_R and whole_in((i + 0.5) * CELL, (j + 0.5) * CELL, rects, rect_room, doors, BODY_R) == k
    return goal


def narrow(home, width):
    """The same home with every doorway width m wide, made narrower the same on both sides."""
    doors, walls = [], []
    for x0, y0, x1, y1 in home["doors"]:
        flat = x1 - x0 > y1 - y0
        cut = (max(x1 - x0, y1 - y0) - width) / 2
        a, b = cut * flat, cut * (not flat)
        doors.append([x0 + a, y0 + b, x1 - a, y1 - b])
        if cut > 1e-9:
            walls += [[x0, y0, x0 + a if flat else x1, y1 if flat else y0 + b], [x1 - a if flat else x0, y0 if flat else y1 - b, x1, y1]]
    return {**home, "doors": doors, "walls": home["walls"] + walls}


def town(seeds, levels=LEVELS, doors=(0.90,)):
    """Every seed at every level. The door widths go round from home to home."""
    legal(seeds)
    built = [(seed, level) for seed in seeds for level in levels]
    return pack([narrow(homes.make_home(*b), doors[(k // len(levels) + k) % len(doors)]) for k, b in enumerate(built)])


def pack(built):
    def padded(rows, fill=0.0):
        out = np.full((len(rows), max(map(len, rows)), *np.shape(rows[0])[1:]), fill, np.asarray(rows[0]).dtype)
        for k, row in enumerate(rows):
            out[k, :len(row)] = row
        return out

    boxes, (rects, names) = [homes.boxes(h) for h in built], zip(*map(rooms_of, built))
    for h, placed in zip(built, boxes):
        if not np.array_equal(placed[:len(h["walls"])], np.reshape(h["walls"], (-1, 4))):
            raise ValueError(f"home {h['seed']}: its inside walls don't come first, so they'd get the paint of a chair")
    size, doors = np.array([h["size"] for h in built], float), [np.array(h["doors"], float) for h in built]
    grid, maps = np.floor(size / CELL + 1e-6).astype(np.int64), []
    n_rooms = np.array([n.max() + 1 for n in names])
    first = np.zeros((len(built), n_rooms.max()), np.int64)
    at = 0
    for h in range(len(built)):
        room = clearance(*grid[h], size[h], boxes[h])
        for k in range(n_rooms[h]):
            way = ways(room, goal_of(room, k, rects[h], names[h], doors[h]))
            maps.append(np.minimum(way * 1000, 65535).astype(np.uint16).ravel())
            first[h, k] = at
            at += way.size
    return Town(size, padded(boxes), np.array(list(map(len, boxes))), np.array([len(h["walls"]) for h in built]), padded(rects), padded(list(names), -1), padded(doors), n_rooms, grid, np.concatenate(maps), first)


@njit()
def togo(t, h, k, x, y):
    i, j = min(max(int(x / CELL), 0), t.grid[h, 0] - 1), min(max(int(y / CELL), 0), t.grid[h, 1] - 1)
    return t.way[t.first[h, k] + i * t.grid[h, 1] + j] / 1000


@njit()
def nearest(t, h, been, x, y):
    """The closest room she hasn't been in, and how far it is. -1 when she has seen them all."""
    best, pick = np.inf, -1
    for k in range(t.n_rooms[h]):
        if not been >> k & 1:
            far = togo(t, h, k, x, y)
            if far < best:
                best, pick = far, k
    return pick, best


@njit()
def tell(t, h, k, now, drawn, power, draft, looks, left, out):
    """Everything: how she flies, what pushes her, the way to the next room, the next doorway and the walls around her, all as seen from her nose."""
    x, y, heading = now[0], now[1], now[4]
    c, s = math.cos(heading), math.sin(heading)
    out[:] = 0
    out[0], out[1], out[2] = (now[2] * c + now[3] * s) / 0.1, (now[3] * c - now[2] * s) / 0.1, now[5] / 0.3
    out[3], out[4], out[5] = now[6], now[7], max(now[8], 0) / 12 * now[9]
    clock = now[10]
    angle = draft[1] + math.sin(2 * math.pi * clock / draft[2] + draft[4]) + math.sin(2 * math.pi * clock / draft[3] + draft[5]) - heading
    out[6], out[7] = draft[0] * math.cos(angle) / 0.05, draft[0] * math.sin(angle) / 0.05
    out[8], out[9], out[10], out[11] = math.log(drawn[0] / AS_BUILT), (drawn[1] - 0.29) * 10, math.log(drawn[2] / 0.48), drawn[3] / 20
    out[12], out[13], out[46], out[47] = drawn[12] - 1.5, drawn[13] * 5, (power - 0.8) * 5, drawn[15]
    if k >= 0:
        ny, base = t.grid[h, 1], t.first[h, k]
        i, j, spot, gate = min(int(x / CELL), t.grid[h, 0] - 1), min(int(y / CELL), ny - 1), 0, -1
        out[14] = min(t.way[base + i * ny + j] / 1000, 8.0) / 4
        for step in range(600):
            for d in range(len(t.doors[h])):
                if gate < 0 and t.doors[h, d, 2] > 0 and fast.gap((i + 0.5) * CELL, (j + 0.5) * CELL, t.doors[h, d]) == 0:
                    gate = d
            if gate >= 0 and spot == len(SPOTS):
                break
            bi, bj, here, fall = i, j, float(t.way[base + i * ny + j]), 0.0
            for di in range(-1, 2):
                for dj in range(-1, 2):
                    a, b = i + di, j + dj
                    if (di or dj) and 0 <= a < t.grid[h, 0] and 0 <= b < ny:
                        drop = (here - t.way[base + a * ny + b]) / math.sqrt(di * di + dj * dj)
                        if drop > fall:
                            fall, bi, bj = drop, a, b
            i, j = bi, bj
            if spot < len(SPOTS) and step + 1 == SPOTS[spot]:
                dx, dy = (i + 0.5) * CELL - x, (j + 0.5) * CELL - y
                out[15 + 2 * spot], out[16 + 2 * spot] = dx * c + dy * s, dy * c - dx * s
                spot += 1
        if gate >= 0:
            door = t.doors[h, gate]
            dx, dy, flat = (door[0] + door[2]) / 2 - x, (door[1] + door[3]) / 2 - y, door[2] - door[0] > door[3] - door[1]
            ahead, aside = (s, c) if flat else (c, -s)
            sign = 1.0 if ahead * out[19] + aside * out[20] >= 0 else -1.0
            out[41], out[42] = min(max(dx * c + dy * s, -3.0), 3.0), min(max(dy * c - dx * s, -3.0), 3.0)
            out[43], out[44], out[45] = sign * ahead, sign * aside, (max(door[2] - door[0], door[3] - door[1]) - 2 * BODY_R) * 5
    n = t.n_boxes[h]
    open_all = np.zeros(4 + n, np.bool_)
    for a in range(8):
        out[21 + a] = (fast.ray(x, y, heading + a * math.pi / 4, t.size[h], t.boxes[h, :n], 2.0 + BODY_R, open_all) - BODY_R) / 2
    out[29:39] = looks[-10:]
    out[39], out[40] = left, k >= 0


@njit()
def first_look(rng, t, h, now, drawn, draft, looks, knobs, shine):
    """What she reads before her first move. fast.step() takes it with a copy of her, so it follows every rule the later looks do, and she stays where she is."""
    n, copy = t.n_boxes[h], now.copy()
    looks[:] = 0
    fast.step(rng, 0, copy, t.size[h], t.boxes[h, :n], np.zeros((0, 2)), np.zeros(0, np.bool_), drawn, draft[:6], looks, knobs, np.zeros(4 + n, np.bool_), True, shine[:4 + n])
    looks[-8:-1] = 0
    now[13], now[14:18] = copy[13] > 0, copy[14:18]


@njit()
def enter(rng, t, h, near, facing, now, drawn, draft, looks, knobs, shine):
    """Puts her in a home, whole and still: within near m of the next room, facing the way there give or take facing."""
    for tries in range(4000):
        x, y = rng.uniform(BODY_R, t.size[h, 0] - BODY_R), rng.uniform(BODY_R, t.size[h, 1] - BODY_R)
        here = whole_in(x, y, t.rects[h], t.rect_room[h], t.doors[h], BODY_R)
        if here < 0 or not fast.fits(x, y, t.size[h], t.boxes[h, :t.n_boxes[h]], BODY_R + 0.02):
            continue
        k, far = nearest(t, h, 1 << here, x, y)
        if far < 60 and (far <= near or tries >= 3000):
            break
    else:
        raise ValueError("no free spot to start in this home")
    now[:] = 0
    now[0], now[1], now[4] = x, y, 0.0
    told = np.zeros(TOLD)
    tell(t, h, k, now, drawn, 1.0, draft, looks, 1.0, told)
    now[4] = math.atan2(told[18], told[17]) + rng.uniform(-facing, facing)
    first_look(rng, t, h, now, drawn, draft, looks, knobs, shine)
    return 1 << here


@njit()
def fly(rng, t, home, moves, now, drawn, draft, looks, been, ticks, whole, knobs, shine, pay, over, news, hits):
    """One decision for everybody. pay: 1 for a new room, 0.2 for each metre closer to the next one, minus HIT for each hard hit."""
    none, nobody = np.zeros((0, 2)), np.zeros(0, np.bool_)
    for e in range(len(home)):
        h, n = home[e], t.n_boxes[home[e]]
        weak = np.zeros(4 + n, np.bool_)
        k, before = nearest(t, h, been[e], now[e, 0], now[e, 1])
        news[e], hits[e] = 0, 0
        for look in range(HOLD):
            _, hard, _, _ = fast.step(rng, moves[e, look], now[e], t.size[h], t.boxes[h, :n], none, nobody, drawn[e], draft[e, :6], looks[e], knobs[e], weak, True, shine[e, :4 + n])
            draft[e, 1] += draft[e, 6] * TICK
            hits[e] += hard
            ticks[e] += 1
            here = whole_in(now[e, 0], now[e, 1], t.rects[h], t.rect_room[h], t.doors[h], BODY_R)
            if here >= 0 and not been[e] >> here & 1:
                been[e] |= 1 << here
                news[e] += 1
        after = togo(t, h, k, now[e, 0], now[e, 1]) if k >= 0 else 0.0
        pay[e] = news[e] + 0.2 * (before - after if k >= 0 else 0.0) - HIT * hits[e]
        over[e] = ticks[e] >= whole[e] or been[e] == (1 << t.n_rooms[h]) - 1


class Flock:
    def __init__(self, place, n, seed, eyes="front", power=None, middle=None, air=0.0):
        """None for power draws it from her chip's 0.6 up to 1. None for middle flies the middle body on half of the trips and a drawn one on the rest. The draws are the same whatever I pick."""
        self.town, self.rng, self.power, self.middle, self.air = place, np.random.default_rng(seed), power, middle, air
        self.light_dice = np.random.default_rng([seed, 2])
        with tempfile.TemporaryDirectory() as folder:
            self.body = body.load(judge.bodies([eyes], folder)[eyes])
        self.knobs = np.tile(np.array([self.body[k] for k in fast.KNOBS], float), (n, 1))
        self.home, self.been, self.ticks, self.whole = (np.zeros(n, np.int64) for _ in range(4))
        self.now, self.drawn, self.draft, self.looks = np.zeros((n, 18)), np.zeros((n, ROW)), np.zeros((n, 7)), np.zeros((n, LOOKS), np.float32)
        self.shine = np.zeros((n, 4 + place.boxes.shape[1]))
        self.pay, self.over, self.news, self.hits = np.zeros(n), np.zeros(n, bool), np.zeros(n, np.int64), np.zeros(n, np.int64)

    def body_of(self, rng):
        power, middle, physics = rng.uniform(self.body["default_power"], 1), rng.random() < 0.5, shaken(rng)
        drawn = (*physics, *fast.Trouble(), *chip(self.body, rng, physics.thrust))
        if middle if self.middle is None else self.middle:
            drawn = (*NOMINAL, *fast.Trouble(), *chip(self.body))
        return (power if self.power is None else self.power, drawn,
                (self.air, rng.uniform(-np.pi, np.pi), *rng.uniform(30, 120, 2), *rng.uniform(-np.pi, np.pi, 2), rng.choice((-1, 1)) * 2 * np.pi / np.exp(rng.uniform(*np.log(AROUND_S)))))

    def check_rows(self):
        """numba reads junk past the end of a short row and says nothing."""
        for name, long in (("drawn", ROW), ("shine", 4 + self.town.n_boxes.max())):
            if getattr(self, name).shape != (len(self.home), long):
                raise ValueError(f"her {name} row is {getattr(self, name).shape[1]} long, and it has to be {long}")

    def begin(self, who, home, near=np.inf, facing=np.pi, seconds=600):
        self.check_rows()
        for e, h in zip(who, home):
            self.knobs[e, 0], self.drawn[e, :BODY_ROW], self.draft[e] = self.body_of(self.rng)
            eye, shine = new_nose(self.light_dice, self.town.n_walls[h], self.town.n_boxes[h])
            self.drawn[e, BODY_ROW:], self.shine[e] = (*eye, *fast.SENSOR), 0
            self.shine[e, :len(shine)] = shine
            self.home[e], self.ticks[e], self.whole[e] = h, 0, round(seconds / TICK)
            self.been[e] = enter(self.rng, self.town, h, near, facing, self.now[e], self.drawn[e], self.draft[e], self.looks[e], self.knobs[e], self.shine[e])

    def step(self, moves):
        """One move each, held for HOLD looks, or HOLD moves each."""
        self.check_rows()
        moves = np.ascontiguousarray(np.broadcast_to(np.reshape(moves, (len(self.home), -1)), (len(self.home), HOLD)), np.int64)
        fly(self.rng, self.town, self.home, moves, self.now, self.drawn, self.draft, self.looks, self.been, self.ticks, self.whole, self.knobs, self.shine, self.pay, self.over, self.news, self.hits)

    def told(self):
        out = np.zeros((len(self.home), TOLD), np.float32)
        tell_all(self.town, self.home, self.been, self.now, self.drawn, self.knobs, self.draft, self.looks, self.ticks, self.whole, out)
        return out


@njit()
def tell_all(t, home, been, now, drawn, knobs, draft, looks, ticks, whole, out):
    row = np.zeros(TOLD)
    for e in range(len(home)):
        k, _ = nearest(t, home[e], been[e], now[e, 0], now[e, 1])
        tell(t, home[e], k, now[e], drawn[e], knobs[e, 0], draft[e], looks[e], 1 - ticks[e] / whole[e], row)
        out[e] = row
