"""How her home, her body and her sensor look in the live window. Looks only: nothing here touches the flying."""

import math
from typing import NamedTuple

import newton
import numpy as np
import warp as wp
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from belfy3d import ARM, EYE, HALF, HANGS, HUB, LONG, LOW, ROOM, SIDE, SLANT, TALL, WIDE, R, lay

LOOKS = {
    "wall": ((0.83, 0.82, 0.79), 0.95, 0, "plaster"),
    "cut": ((0.2, 0.21, 0.24), 0.95, 0, None),
    "solid": ((0.33, 0.34, 0.37), 0.95, 0, None),
    "ceiling": ((0.92, 0.92, 0.91), 1, 0, None),
    "path": ((0.33, 0.3, 0.62), 1, 0, None),
    "trim": ((0.86, 0.85, 0.83), 0.7, 0, None),
    "floor": ((1, 1, 1), 0.75, 0, "floor"),
    "ground": ((0.72, 0.71, 0.69), 1, 0, "grid"),
    "oak": ((0.77, 0.62, 0.45), 0.7, 0, "wood"),
    "walnut": ((0.46, 0.33, 0.24), 0.65, 0, "wood"),
    "cream": ((0.84, 0.82, 0.77), 0.6, 0, None),
    "sage": ((0.53, 0.58, 0.52), 0.65, 0, None),
    "slate": ((0.36, 0.42, 0.47), 0.65, 0, None),
    "steel": ((0.66, 0.68, 0.7), 0.42, 0.75, None),
    "dark": ((0.12, 0.125, 0.135), 0.45, 0, None),
    "ink": ((0.3, 0.33, 0.37), 1, 0, None),
    "paper": ((0.9, 0.9, 0.89), 0.9, 0, None),
    "foil": ((0.93, 0.93, 0.96), 0.36, 0.52, None),
    "face": ((0.93, 0.93, 0.96), 0.36, 0.52, "face"),
    "fin": ((0.74, 0.76, 0.87), 0.4, 0, None),
    "board": ((0.1, 0.36, 0.22), 0.5, 0, None),
    "red": ((0.62, 0.11, 0.12), 0.5, 0, None),
    "purple": ((0.36, 0.2, 0.5), 0.5, 0, None),
    "yellow": ((0.85, 0.65, 0.2), 0.5, 0, None),
    "sofa": ((0.55, 0.57, 0.62), 0.95, 0, None),
    "duvet": ((0.62, 0.63, 0.74), 0.95, 0, None),
    "rug": ((0.72, 0.68, 0.63), 1, 0, None),
    "proof": ((0.93, 0.36, 0.1), 1, 0, None),
    "servo": ((0.16, 0.3, 0.6), 0.4, 0, None),
    "marker": ((0.95, 0.1, 0.5), 1, 0, None),
}
SPINES = {
    "brick": (0.56, 0.37, 0.32), "sand": (0.74, 0.67, 0.55), "teal": (0.4, 0.51, 0.52), "navy": (0.31, 0.36, 0.45),
    "moss": (0.49, 0.51, 0.41), "bone": (0.84, 0.82, 0.76), "ash": (0.57, 0.57, 0.58),
}
PRINTS = {}
LOOKS |= {name: (color, 0.85, 0, None) for name, color in SPINES.items()}
FIRST = 9
FINISHES = (("oak", "cream"), ("walnut", "cream"), ("oak", "sage"), ("walnut", "slate"))


class Piece(NamedTuple):
    look: str
    low: tuple
    high: tuple
    box: int | None = None
    side: int = -1
    bevel: float = 0.0


class Unit:
    """One piece of furniture, built from its back left corner, turned so its front faces the open room."""

    def __init__(self, out, k, box, side, finish, dice):
        self.out, self.k, self.side, self.dice = out, k, side, dice
        self.x0, self.y0, self.x1, self.y1 = box
        self.body, self.front = finish
        size = self.x1 - self.x0, self.y1 - self.y0
        self.w, self.d = size[::-1] if side < 2 else size

    def put(self, look, x0, x1, y0, y1, z0, z1, bevel=0.003):
        a, b, c, e = lay((self.x0, self.y0, self.x1, self.y1), self.side, x0, x1, y0, y1)
        self.out.append(Piece(look, (a, b, z0), (c, e, z1), self.k, bevel=bevel))

    def doors(self, x0, x1, z0, z1, wish=0.5, handle="dark", look=None, framed=True):
        d, look = self.d, look or self.front
        n = max(1, round((x1 - x0) / wish))
        step = (x1 - x0) / n
        for i in range(n):
            a, b = x0 + i * step + 0.002, x0 + (i + 1) * step - 0.002
            self.put(look, a, b, d - 0.04, d - 0.026, z0 + 0.002, z1 - 0.002)
            if framed:
                for u0, u1, v0, v1 in ((a, a + 0.055, z0, z1), (b - 0.055, b, z0, z1), (a + 0.055, b - 0.055, z1 - 0.06, z1), (a + 0.055, b - 0.055, z0, z0 + 0.06)):
                    self.put(look, u0, u1, d - 0.03, d - 0.019, v0 + 0.002, v1 - 0.002, 0.002)
            left = i % 2 == 1 if n > 1 else x0 > 0
            at = a + 0.022 if left else b - 0.034
            tall = min(0.22, 0.4 * (z1 - z0))
            grip = z1 - tall - 0.07 if z1 < 1 else z0 + 0.07 if z0 > 1 else 0.95
            self.put(handle, at, at + 0.012, d - 0.019, d, grip, grip + tall, 0.004)

    def drawers(self, x0, x1, z0, z1, n):
        d, step = self.d, (z1 - z0) / n
        for i in range(n):
            a, b = z0 + i * step + 0.002, z0 + (i + 1) * step - 0.002
            self.put(self.front, x0 + 0.002, x1 - 0.002, d - 0.04, d - 0.019, a, b)
            middle, long = (x0 + x1) / 2, min(0.16, 0.3 * (x1 - x0))
            self.put("dark", middle - long / 2, middle + long / 2, d - 0.019, d, b - 0.05, b - 0.038, 0.004)

    def shell(self, plinth=0.07):
        w, d = self.w, self.d
        self.put("dark", 0.0, w, 0, d - 0.06, 0, plinth, 0)
        self.put(self.body, 0, w, 0, d - 0.041, plinth, TALL - 0.025)
        self.put(self.body, 0, w, 0, d, TALL - 0.025, TALL, 0.004)

    def shelves(self, z0):
        w, d = self.w, self.d
        self.put("dark", 0.0, w, 0, d - 0.03, 0, 0.06, 0)
        self.put(self.body, 0.02, w - 0.02, 0, 0.012, 0.06, TALL - 0.025, 0)
        for x in (0, w - 0.022):
            self.put(self.body, x, x + 0.022, 0, d, 0.06, TALL - 0.025, 0.002)
        self.put(self.body, 0, w, 0, d, TALL - 0.025, TALL, 0.003)
        n = max(2, round((TALL - z0) / 0.34))
        step = (TALL - 0.025 - z0) / n
        for i in range(n):
            z = z0 + i * step
            self.put(self.body, 0.022, w - 0.022, 0.012, d - 0.006, z, z + 0.022, 0.002)
            self.fill(0.03, w - 0.03, z + 0.022, step - 0.022)

    def fill(self, x, end, z, gap):
        dice, d = self.dice, self.d
        deep = min(d - 0.04, 0.24)
        while end - x > 0.11:
            kind = dice.random()
            if kind < 0.72:
                run = min(end - x, dice.uniform(0.12, 0.34))
                tall, stop = dice.uniform(0.62, 0.8) * gap, x + run
                while x < stop - 0.02:
                    thick = dice.uniform(0.016, 0.036)
                    high = min(tall * dice.uniform(0.86, 1.08), gap - 0.02)
                    self.put(dice.choice(list(SPINES)), x, x + thick - 0.001, d - 0.03 - deep * dice.uniform(0.75, 0.9), d - 0.03 - dice.uniform(0, 0.012), z, z + high, 0.003)
                    x += thick
            elif kind < 0.86 and end - x > 0.2:
                wide = min(end - x, dice.uniform(0.2, 0.3))
                self.put(dice.choice(["sand", "ash", "cream"]), x + 0.01, x + wide - 0.01, 0.03, d - 0.035, z, z + 0.62 * gap, 0.012)
                x += wide
            else:
                wide = min(end - x, dice.uniform(0.09, 0.13))
                foot = dice.uniform(0.05, 0.08)
                self.put(dice.choice(["bone", "teal", "slate"]), x + 0.02, x + 0.02 + foot, d - 0.12, d - 0.12 + foot, z, z + dice.uniform(0.35, 0.6) * gap, 0.018)
                x += wide

    def fridge(self):
        w, d = self.w, self.d
        self.put("dark", 0.0, w, 0, d - 0.05, 0, 0.05, 0)
        self.put("steel", 0, w, 0, d - 0.075, 0.05, TALL, 0.006)
        self.put("dark", 0.01, w - 0.01, d - 0.075, d - 0.068, 0.06, TALL - 0.001, 0)
        for z0, z1, grip in ((0.055, 0.68, 0.3), (0.686, TALL, 0.76)):
            self.put("steel", 0, w, d - 0.068, d - 0.03, z0, z1, 0.008)
            self.put("dark", w - 0.07, w - 0.05, d - 0.03, d, grip, grip + (0.3 if z0 < 0.5 else 0.6), 0.006)

    def oven(self):
        w = self.w
        self.shell()
        edge, top = w - min(0.6, 0.6 * w), TALL - 0.025
        self.doors(0, edge, 0.07, 1.35)
        self.doors(0, edge, 1.35, top)
        self.drawers(edge, w, 0.07, 0.7, 2)
        d = self.d
        for z0, z1 in ((0.7, 1.28), (1.28, 1.62)):
            self.put("steel", edge + 0.003, w - 0.003, d - 0.04, d - 0.022, z0 + 0.003, z1 - 0.003)
            self.put("dark", edge + 0.03, w - 0.03, d - 0.024, d - 0.018, z0 + 0.03, z1 - 0.12, 0.002)
            self.put("dark", edge + 0.03, w - 0.03, d - 0.024, d - 0.018, z1 - 0.06, z1 - 0.025, 0.002)
            self.put("steel", edge + 0.06, w - 0.06, d - 0.018, d, z1 - 0.1, z1 - 0.085, 0.005)
        self.doors(edge, w, 1.62, top, 0.6)

    def build(self, kind):
        w, top = self.w, TALL - 0.025
        if kind == "fridge":
            self.fridge()
        elif kind == "oven":
            self.oven()
        elif kind == "wardrobe":
            self.shell()
            self.doors(0, w, 0.07, top)
        elif kind == "chest":
            self.shell()
            self.drawers(0, w, 0.07, 0.8, 3)
            self.doors(0, w, 0.8, top)
        elif w > 0.6:
            self.shelves(0.62)
            self.put(self.body, 0.0, w, 0.0, self.d - 0.041, 0.06, 0.62, 0)
            self.doors(0.0, w, 0.06, 0.62)
        else:
            self.shelves(0.06)

    def low(self, name):
        """The low things. self.k moves on by one for each of the simulator's boxes, in the order LOW lists them."""
        put, boxes, wood = self.put, LOW[name][2], self.body
        if name == "sofa":
            put("dark", 0.02, 1.68, 0.02, 0.83, 0, 0.05, 0)
            put("sofa", 0, 1.7, 0, 0.85, 0.05, 0.25, 0.02)
            put("sofa", 0, 1.7, 0, 0.24, 0.25, 0.42, 0)
            for x in (0, 0.85):
                put("sofa", x, x + 0.85, 0.24, 0.85, 0.25, 0.42, 0.035)
            self.k += 1
            for x in (0, 0.85):
                put("sofa", x, x + 0.85, 0, 0.24, 0.42, 0.85, 0.05)
            for x0, x1, y0, y1, z0, z1 in boxes[2:]:
                self.k += 1
                put("sofa", x0, x1, y0, y1, z0, z1, 0.03)
        elif name == "bed":
            put(wood, 0, 1.4, 0.05, 2, 0, 0.22, 0.01)
            put("paper", 0.01, 1.39, 0.05, 1.99, 0.22, 0.42, 0.03)
            put("duvet", 0, 1.4, 0.55, 2, 0.4, 0.55, 0.05)
            for x in (0.02, 0.71):
                put("paper", x, x + 0.67, 0.06, 0.55, 0.42, 0.55, 0.05)
            self.k += 1
            put(wood, 0, 1.4, 0, 0.05, 0, 1, 0.01)
        elif name == "tv":
            put(wood, 0, 1.4, 0, 0.35, 0, 0.45, 0.006)
            for x in (0, 0.7):
                put(self.front, x + 0.005, x + 0.695, 0.35, 0.38, 0.02, 0.44, 0.004)
            self.k += 1
            put("dark", *boxes[1], 0.006)
        else:
            for j, box in enumerate(boxes):
                self.k += j > 0
                put(wood, *box, 0.006)
        self.k += 1
        return self.k


def furniture(out, k, box, inside, home_finish, dice, kitchen):
    x0, y0, x1, y1 = box
    probes = np.linspace(0.1, 0.9, 5)
    free = []
    for side in range(4):
        across = side < 2
        a = (y0 + probes * (y1 - y0)) if across else (x0 + probes * (x1 - x0))
        edge, way = ((x0, -1), (x1, 1), (y0, -1), (y1, 1))[side]
        spots = [np.stack([np.full(5, edge + way * r), a] if across else [a, np.full(5, edge + way * r)], 1) for r in (0.1, 0.35)]
        long = (y1 - y0 if across else x1 - x0) / max(x1 - x0, y1 - y0)
        free.append(1 - np.mean([inside(s) for s in spots]) + 0.8 * long)
    side = int(np.argmax(free))
    wide, deep = (y1 - y0, x1 - x0) if side < 2 else (x1 - x0, y1 - y0)
    if deep > 0.9:
        cut = (x0 + x1) / 2 if side < 2 else (y0 + y1) / 2
        halves = [((x0, y0, cut, y1), 0), ((cut, y0, x1, y1), 1)] if side < 2 else [((x0, y0, x1, cut), 2), ((x0, cut, x1, y1), 3)]
        for half, way in halves:
            Unit(out, k, half, way, home_finish, dice).build("wardrobe")
        return
    if k in kitchen:
        kind = "fridge" if wide < 0.8 else "oven"
    else:
        kind = "shelves" if deep < 0.35 else "chest" if wide < 0.5 else "wardrobe"
    Unit(out, k, box, side, home_finish, dice).build(kind)


def furnished(home, things=()):
    """Every piece to draw. box says which of the simulator's boxes it belongs to, None is flat trim."""
    wide, deep, n, walls = float(home[0]), float(home[1]), int(home[4]), int(home[5])
    rows = home[7 : 7 + 4 * n].reshape(-1, 4).astype(float).round(3)
    dice = np.random.default_rng(np.round(home[: 7 + 4 * n] * 100).astype(np.int64) + 1000)
    finish, out = FINISHES[dice.integers(len(FINISHES))], []

    def inside(spots):
        x, y = spots.T
        hit = (x < 0) | (x > wide) | (y < 0) | (y > deep)
        for x0, y0, x1, y1 in rows:
            hit |= (x > x0) & (x < x1) & (y > y0) & (y < y1)
        return hit

    size = rows[:, 2:] - rows[:, :2]
    small = desk = None
    for k in range(walls, n):
        if small is None and 0.55 < size[k].min() and size[k].max() < 0.7:
            touch = [j for j in range(walls, n) if 1 < size[j].max() < 1.1 and size[j].min() < 0.6 and (rows[k, :2] <= rows[j, 2:] + 0.02).all() and (rows[j, :2] <= rows[k, 2:] + 0.02).all()]
            small, desk = k, touch[0] if touch else None
    lip = lambda box, by: (max(box[0] - by, 0.003), max(box[1] - by, 0.003), min(box[2] + by, wide - 0.003), min(box[3] + by, deep - 0.003))
    for k, box in enumerate(rows):
        if k >= walls:
            furniture(out, k, box, inside, finish, dice, (small, desk))
            continue
        low, high = np.maximum(box[:2] - 0.002, 0), np.minimum(box[2:] + 0.002, (wide, deep))
        out.append(Piece("wall", (*low, 0), (*high, ROOM - 0.006), k))
        solid = size[k].min() > 0.2
        out.append(Piece("solid" if solid else "cut", (*low, ROOM - 0.006), (*high, ROOM - 0.002 * solid), k))
        skirt = lip(box, 0.012)
        out.append(Piece("trim", (*skirt[:2], 0), (*skirt[2:], 0.09), bevel=0.004))
    sides = ((-0.1, -0.1, 0, deep + 0.1), (wide, -0.1, wide + 0.1, deep + 0.1), (0, -0.1, wide, 0), (0, deep, wide, deep + 0.1))
    for k, box in enumerate(sides):
        trim = (0, 0.006) if k < 2 else (0.006, 0)
        out.append(Piece("wall", (box[0] + trim[0], box[1] + trim[1], 0.006), (box[2] - trim[0], box[3] - trim[1], ROOM - 0.006), n + k, k))
        out.append(Piece("cut", (*box[:2], ROOM - 0.006), (*box[2:], ROOM), n + k, k))
        out.append(Piece("cut", (*box[:2], 0), (*box[2:], 0.006), n + k))
        for end in (0, 1):
            low, high = list(box[:2]), list(box[2:])
            along = 1 if k < 2 else 0
            (high if end == 0 else low)[along] = low[along] + 0.006 if end == 0 else high[along] - 0.006
            if k == 2:
                high[1] -= 0.003
            elif k == 3:
                low[1] += 0.003
            out.append(Piece("cut", (*low, 0.006), (*high, ROOM - 0.006), n + k, k))
        skirt = lip((box[0] - 0.012, box[1] - 0.012, box[2] + 0.012, box[3] + 0.012), 0)
        out.append(Piece("trim", (*skirt[:2], 0), (*skirt[2:], 0.09), None, k, 0.004))
    for x0, y0, x1, y1 in home[152:164].reshape(-1, 4).astype(float):
        if x1 <= x0:
            continue
        along = 0 if x1 - x0 > y1 - y0 else 1
        out.append(Piece("oak", (x0, y0, 0), (x1, y1, 0.005)))
        for end, way in (((x0, y0)[along], 1), ((x1, y1)[along], -1)):
            low, high = [x0 - 0.016, y0 - 0.016], [x1 + 0.016, y1 + 0.016]
            low[along], high[along] = sorted((end - way * 0.07, end + way * 0.014))
            out.append(Piece("trim", (*low, 0), (*high, ROOM - 0.001), bevel=0.003))
    k, rooms = n + 4, home[127:147].reshape(-1, 4).astype(float)
    for name, box, side in things:
        k = Unit(out, k, box, side, finish, dice).low(name)
        if name == "sofa":
            x0, y0, x1, y1 = lay(box, side, -0.25, 1.95, 0.45, 2.1)
            a, b, c, d = next(r for r in rooms if r[0] <= box[0] and box[2] <= r[2] and r[1] <= box[1] and box[3] <= r[3])
            out.append(Piece("rug", (max(x0, a), max(y0, b), 0), (min(x1, c), min(y1, d), 0.012), bevel=0.004))
    return out


CORNERS = np.array([(x, y, z) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)], float)


def cube():
    at = lambda s, a: 4 * (s[0] > 0) * 3 + 2 * (s[1] > 0) * 3 + (s[2] > 0) * 3 + a
    quads = []
    for a in range(3):
        b, c = (a + 1) % 3, (a + 2) % 3
        for s in (-1, 1):
            loop = []
            for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                spot = np.zeros(3)
                spot[[a, b, c]] = s, u, v
                loop.append(at(spot, a))
            quads.append(loop)
            for t in (-1, 1):
                one, two = np.zeros(3), np.zeros(3)
                one[[a, b, c]], two[[a, b, c]] = (-1, s, t), (1, s, t)
                quads.append([at(one, b), at(two, b), at(two, c), at(one, c)])
    tris = [t for q in quads for t in ((q[0], q[1], q[2]), (q[0], q[2], q[3]))] + [(3 * k, 3 * k + 1, 3 * k + 2) for k in range(8)]
    way = np.repeat(CORNERS, 3, 0) * (1 - 0.1 * (1 - np.tile(np.eye(3), (8, 1))))
    flip = lambda t: np.dot(np.cross(way[t[1]] - way[t[0]], way[t[2]] - way[t[0]]), way[list(t)].sum(0)) < 0
    return np.array([(t[0], t[2], t[1]) if flip(t) else t for t in tris])


CUBE = cube()


def blocks(low, high, bevel):
    middle, half = (low + high) / 2, (high - low) / 2
    soft = np.minimum(np.broadcast_to(bevel, len(low)), 0.3 * half.min(1))[:, None, None]
    face = np.tile(np.eye(3), (8, 1))
    sign = np.repeat(CORNERS, 3, 0)
    points = middle[:, None] + sign * (half[:, None] - soft * (1 - face))
    tris = (CUBE[None] + 24 * np.arange(len(low))[:, None, None]).reshape(-1, 3)
    return points.reshape(-1, 3), np.tile(sign * face, (len(low), 1)), tris


def spread(points, low, high, how):
    """Where each corner lands on its picture: along the grain, up the wall, or once across the whole piece."""
    n = len(low)
    p, face = points.reshape(n, 24, 3), np.tile(np.arange(3), 8)
    size = high - low
    if how == "wood":
        long = np.where(size[:, 2] > 0.6, 2, size.argmax(1))[:, None]
        v = np.where(face == long, (face + 1) % 3, long)
        u = 3 - face - v
        shift = np.stack([low @ (12.98, 78.23, 37.71), low @ (39.34, 11.13, 83.15)], 1)[:, None] % 1
        return np.stack([np.take_along_axis(p, u[..., None], 2)[..., 0], np.take_along_axis(p, v[..., None], 2)[..., 0]], 2).reshape(-1, 2) + np.repeat(shift, 24, 0).reshape(-1, 2)
    u, v = np.where(face == 0, 1, 0), np.where(face == 2, 1, 2)
    if how == "floor":
        p = (p - low[:, None]) / size[:, None]
    elif how == "plaster":
        p = p / ROOM
    rows = np.arange(24)
    return np.stack([p[:, rows, u], p[:, rows, v]], 2).reshape(-1, 2)


def haze(dice, n, along, across):
    y, x = np.fft.fftfreq(n)[:, None], np.fft.rfftfreq(n)
    out = np.fft.irfft2(np.fft.rfft2(dice.standard_normal((n, n))) * np.exp(-20 * ((y * along) ** 2 + (x * across) ** 2)), (n, n))
    return out / out.std()


def paint(shade, color=(1, 1, 1)):
    return (np.clip(shade[..., None] * np.array(color), 0, 1) * 255).astype(np.uint8)


def pictures():
    dice = np.random.default_rng(4)
    up = np.linspace(1, 0, 512)[:, None]
    out = {"plaster": paint(0.97 + 0.003 * haze(dice, 512, 2, 2) - 0.2 * np.exp(-up / 0.05) - 0.05 * np.exp(-up / 0.25))}
    out["wood"] = paint(0.9 + 0.035 * haze(dice, 1024, 160, 1.5) + 0.04 * haze(dice, 1024, 260, 14))
    grid = np.full((512, 512), 0.98)
    grid[:, :4] = grid[:4] = 0.86
    out["grid"] = paint(grid)
    out["face"] = face()
    return out


def face():
    """Her own face from brand/belfy-profile-1080.png, held level and printed on the front of the foil. 1,200 dots a metre."""
    big, size = 2, (2045, 824)
    card = Image.new("RGB", (size[0] * big, size[1] * big), (255, 255, 255))
    draw, unit = ImageDraw.Draw(card), 0.95 * big
    spot = lambda x, y: (card.width / 2 + x * unit, card.height / 2 + (y - 70) * unit)
    egg = lambda x, y, a, b, color: draw.ellipse((*spot(x - a, y - b), *spot(x + a, y + b)), fill=color)

    ink, pink = (20, 28, 51), (255, 150, 178)
    for side in (-1, 1):
        egg(side * 113, 0, 65, 80, ink)
        egg(side * 113 - 27, -26, 27, 27, (255, 255, 255))
        egg(side * 113 + 23, 23, 12, 12, (255, 255, 255))
        egg(side * 164, 138, 69, 44, pink)
        egg(side * 164 - 16, 116, 11, 11, (255, 226, 234))
    egg(0, 102, 32, 24, ink)
    turn = np.linspace(0, np.pi, 30)
    for side in (-1, 1):
        draw.line([spot(side * 20 + 20 * math.cos(t), 136 + 19 * math.sin(t)) for t in turn], ink, int(12 * unit), "curve")
        for x in (0, 40):
            egg(side * x, 136, 6, 6, ink)
    return np.array(card.resize(size, Image.Resampling.LANCZOS))


def planks(home, things=()):
    """Oak boards 14 cm wide, darker where furniture and walls keep the light out."""
    dot, wide, deep = 200, float(home[0]), float(home[1])
    dice = np.random.default_rng(9)
    y, x = np.ogrid[: round(deep * dot), : round(wide * dot)]
    row = (y / dot / 0.14).astype(int)
    slide = dice.random(200)[row] * 1.8
    at = (x / dot + slide) / 1.8
    board = at.astype(int)
    tone = dice.normal(0, 1, (200, 20))[row, board]
    grain = haze(dice, 1024, 110, 1.6) + 0.8 * haze(dice, 1024, 220, 9)
    line = grain[(x + (tone * 9999).astype(int)) % 1024, (y + board * 131) % 1024]
    seam = (y / dot % 0.14 < 0.006) | (at % 1 < 0.004)
    shade = Image.new("L", (round(wide * 40), round(deep * 40)), 0)
    draw = ImageDraw.Draw(shade)
    for box in home[7 : 7 + 4 * int(home[4])].reshape(-1, 4) * 40:
        draw.rectangle(box.tolist(), fill=255)
    for _, box, _ in things:
        draw.rectangle([x * 40 for x in box], fill=150)
    draw.rectangle((0, 0, shade.width - 1, shade.height - 1), outline=255, width=3)
    soft = shade.filter(ImageFilter.GaussianBlur(9)).resize((x.size, y.size), Image.Resampling.BICUBIC)
    light = (1 + 0.055 * tone + 0.03 * line) * np.where(seam, 0.72, 1) * (1 - 0.5 * np.asarray(soft) / 255)
    return paint(light, (0.7, 0.595, 0.48))[::-1]


def sheet(p):
    """A skin over a grid of points, closed the long way round: its points, normals and triangles."""
    m, n = p.shape[:2]
    way = np.cross(np.gradient(p, axis=1), np.gradient(p, axis=0))
    way[:, [0, -1]] = way[:, [0]] + way[:, [-1]]
    way[0], way[-1] = way[0].sum(0) + 1e-12 * (p[0].mean(0) - p[1].mean(0)), way[-1].sum(0) + 1e-12 * (p[-1].mean(0) - p[-2].mean(0))
    a = (np.arange(m - 1)[:, None] * n + np.arange(n - 1)).ravel()
    tris = np.concatenate([np.stack([a, a + 1, a + n + 1], 1), np.stack([a, a + n + 1, a + n], 1)])
    return p.reshape(-1, 3), (way / np.maximum(np.linalg.norm(way, axis=2, keepdims=True), 1e-15)).reshape(-1, 3), tris


def balloon():
    """A foil balloon as wide and as tall as the simulator's, with the sharp pleats and flat welded rim real ones have."""
    up, around = np.meshgrid(np.linspace(-1, 1, 129), np.linspace(-np.pi, np.pi, 865), indexing="ij")
    tilt = np.sign(up) * np.abs(up) ** 1.4 * np.pi / 2
    wave = 21 * around + 0.9 * np.sin(3 * around + 1) + 0.8 * np.sin(8 * around)
    crease = (1 - np.abs(np.sin(wave))) ** 2
    long = 0.2 + 0.11 * np.sin(5 * around + 2) * np.sin(13 * around)
    pull = 1 - 0.012 - 0.05 * np.exp(-np.abs(tilt) / long) * crease - 0.022 * np.exp(-np.abs(tilt) / 0.07)
    pull = pull - 0.0025 * np.cos(tilt) ** 2 * (1 + np.sin(7 * around + 9 * tilt) * np.sin(4 * around - 6 * tilt))
    flat, high = R * np.cos(tilt), HALF * np.sin(tilt) * (0.998 - 0.03 * np.exp(-np.abs(tilt) / 0.3) * crease)
    points, normals, tris = sheet(np.stack([flat * pull * np.cos(around), flat * pull * np.sin(around), high], -1))
    along = np.cumsum(np.hypot(*np.diff([flat[:, 0], HALF * np.sin(tilt[:, 0])], axis=1, prepend=0)))
    along = (along - along[0]) / (along[-1] - along[0])
    uvs = np.stack([around / (2 * np.pi) + 0.5, np.broadcast_to(along[:, None], around.shape)], -1).reshape(-1, 2)
    turn = around[0]
    rim = [np.stack([r * np.cos(turn), r * np.sin(turn), lift + (r - 0.93 * R) * 0.16 * np.sin(2 * wave[0])], 1) for r, lift in ((0.93 * R, 0.0012), (R, 0.0006), (R, -0.0006), (0.93 * R, -0.0012))]
    rim = sheet(np.array(rim)[::-1])
    return np.concatenate([points, rim[0]]), np.concatenate([normals, rim[1]]), np.concatenate([tris, rim[2] + len(points)]), np.concatenate([uvs, np.full((len(rim[0]), 2), 0.02)])


def tube(path, thick, sides=10):
    """A round rod or wire along some points, closed at both ends."""
    path = np.array(path, float)
    way = np.gradient(path, axis=0)
    way /= np.linalg.norm(way, axis=1, keepdims=True)
    one = np.cross(way, np.eye(3)[np.abs(way).max(0).argmin()])
    one /= np.linalg.norm(one, axis=1, keepdims=True)
    turn = np.linspace(0, 2 * np.pi, sides + 1)[:, None, None]
    ring = np.cos(turn) * one + np.sin(turn) * np.cross(way, one)
    rows = np.concatenate([path[:1], path, path[-1:]])[:, None] + thick * np.concatenate([0 * ring[:, :1], ring, 0 * ring[:, :1]], 1).transpose(1, 0, 2)
    return sheet(rows)


def droop(a, b, sag, n=14):
    """A wire's path between two spots, hanging down a little in the middle."""
    t = np.linspace(0, 1, n)[:, None]
    return np.array(a) + (np.array(b) - a) * t - np.array([0, 0, sag]) * 4 * t * (1 - t)


def box(look, x0, x1, y0, y1, z0, z1, bevel=0.0006):
    return look, blocks(np.array([(x0, y0, z0)]), np.array([(x1, y1, z1)]), bevel)


def rod(look, thick, *path):
    return look, tube(path, thick)


def wire(look, a, b, sag=0.004):
    return look, tube(droop(a, b, sag), 0.0008, 8)


def chip(t):
    return [
        box("board", -0.018, 0.033, -0.0105, 0.0105, t - 0.003, t - 0.002, 0.0002),
        box("dark", 0.004, 0.011, -0.0035, 0.0035, t - 0.0038, t - 0.003),
        box("steel", 0.016, 0.026, -0.005, 0.005, t - 0.005, t - 0.003),
        box("steel", -0.0195, -0.0125, -0.004, 0.004, t - 0.0055, t - 0.003),
    ]


def battery(t):
    return [box("steel", -0.056, -0.02, 0.012, 0.029, t - 0.0078, t), box("yellow", -0.024, -0.02, 0.012, 0.029, t - 0.0079, t)]


def booster(t):
    return [box("purple", -0.05, -0.0322, -0.027, -0.0157, t - 0.003, t - 0.0015, 0.0002), box("dark", -0.043, -0.038, -0.024, -0.019, t - 0.006, t - 0.003)]


def nose(x, z):
    """Her front distance sensor. x is where its glass ends."""
    return [
        box("paper", x - 0.0065, x - 0.004, -0.0155, 0.0155, z - 0.0155, z + 0.0155, 0.001),
        box("red", x - 0.004, x - 0.0024, -0.0127, 0.0127, z - 0.0127, z + 0.0127, 0.0002),
        box("dark", x - 0.0024, x, -0.0025, 0.0025, z - 0.0015, z + 0.0015, 0.0002),
    ]


def motor(y, side, z):
    return box("servo", -0.012, 0.008, min(y, y - side * 0.0083), max(y, y - side * 0.0083), z - 0.0045, z + 0.0128, 0.001)


def body():
    """Her pack, servos and sensor, where the simulator puts them. Part sizes come from the plan, in metres."""
    t, ear = -HANGS + 0.011, (R - 0.006, 0.0, EYE)
    out = [
        box("paper", -0.058, 0.058, -0.031, 0.031, t, t + 0.005, 0.002),
        *chip(t),
        *battery(t),
        *booster(t),
        rod("servo", 0.004, (0.004, -0.022, t - 0.0045), (0.017, -0.022, t - 0.0045)),
        rod("dark", 0.0016, (0, -ARM, -HANGS), (0, ARM, -HANGS)),
        *nose(R, EYE),
        rod("paper", 0.0014, ear, (0.945 * R, 0, -HALF - 0.004)),
    ]
    for side in (-1, 1):
        y = side * ARM
        out += [
            motor(y, side, -HANGS),
            rod("paper", 0.0032, (0, y - 0.005, -HANGS), (0, y + 0.005, -HANGS)),
            rod("paper", 0.0014, (0.055, side * 0.026, t + 0.002), (ear[0], side * 0.012, ear[2] - 0.012)),
        ]
        out += [wire(look, (0.0, side * 0.0105, t - 0.003 - k * 0.001), (-0.006 + k * 0.002, side * (ARM - 0.009), -HANGS + 0.004), 0.006) for k, look in enumerate(("yellow", "red", "dark"))]
    out += [wire(look, (0.033, y, t - 0.003), (R - 0.007, y / 2, EYE - 0.008), 0.007) for look, y in (("red", 0.006), ("dark", 0.002), ("yellow", -0.002), ("servo", -0.006))]
    out += [wire("red", (-0.02, 0.016, t - 0.004), (-0.036, -0.016, t - 0.002)), wire("dark", (-0.02, 0.019, t - 0.004), (-0.014, 0.0105, t - 0.003))]
    return out


def flipper(side, puff=0.007, sweep=0.035, fingers=()):
    """A seal's flipper, long and mean width as in the simulator, so the same area. She flies on a plain rectangle."""
    down, around = np.meshgrid(0.5 - 0.5 * np.cos(np.linspace(0, np.pi, 48)), np.linspace(0, 2 * np.pi, 97), indexing="ij")
    grow = lambda s: np.clip(s / 0.45, 0, 1) ** 2 * (3 - 2 * np.clip(s / 0.45, 0, 1))
    shape = lambda s: (0.7 + 0.3 * grow(s)) * np.sqrt(np.clip(1 - np.clip((s - 0.35) / 0.65, 0, 1) ** 2.3, 0, 1)) * np.clip(1 - (1 - s / 0.05).clip(0) ** 2, 0, 1) ** 0.5
    half = shape(down) * WIDE / 2 / shape(np.linspace(0, 1, 2001)).mean()
    ribs = 1 + 0.14 * np.cos(7 * np.pi * np.cos(around)) * down
    thick = puff * np.sqrt(np.clip(1.0001 - down**2.5, 0, 1)) * np.clip(half / 0.03, 0, 1) * ribs
    p = np.stack([-thick * np.sin(around), half * np.cos(around) + side * sweep * (down**2 - 0.2), -HUB - LONG * down], -1)
    bones = []
    for end, edge in fingers:
        t = np.linspace(0.02, end, 16)
        middle, wide = np.interp(t, down[:, 0], p[:, 0, 1] + p[:, 48, 1]) / 2, np.interp(t, down[:, 0], half[:, 0])
        across = np.linspace(0.25 * edge * WIDE / 2, edge * wide[-1], 16)
        bones.append(("slate", tube(np.stack([0 * t, middle + side * across, -HUB - LONG * t], 1), 0.0024, 8)))
    return [("fin", sheet(p[::-1])), ("paper", tube([(0, 0, 0.004), (0, 0, -HUB - 0.02)], 0.003)), *bones]


def todays():
    """Each part's spot, its meshes and the axis it flaps around, if it does."""
    return {
        "left": ((0, ARM, -HANGS), flipper(1), (0, 1, 0)),
        "right": ((0, -ARM, -HANGS), flipper(-1), (0, 1, 0)),
        "body": ((0, 0, 0), body(), None),
        "head": ((0, 0, HALF), [("face", balloon())], None),
        "belly": ((0, 0, -HALF), [("foil", balloon())], None),
    }


def outlines(model):
    """The edges of every shape in Newton's own model, read back from the engine: the home's, then hers."""
    kinds, sizes, spots, owner = (x.numpy() for x in (model.shape_type, model.shape_scale, model.shape_transform, model.shape_body))
    pairs = [(i, j) for i in range(8) for j in range(i) if (CORNERS[i] != CORNERS[j]).sum() == 1]
    turn = np.linspace(0, 2 * np.pi, 49)
    ring = np.stack([np.cos(turn), np.sin(turn), 0 * turn], 1)
    out = [], []
    for kind, size, spot, body in zip(kinds, sizes, spots, owner, strict=True):
        if kind == newton.GeoType.BOX:
            edge = CORNERS[np.array(pairs)]
        else:
            edge = np.concatenate([np.stack([r[:-1], r[1:]], 1) for r in (ring, ring[:, [0, 2, 1]], ring[:, [2, 0, 1]])])
        out[int(body >= 0)].append(edge * size + spot[:3])
    return [np.concatenate(x) for x in out]


class Scene:
    def __init__(self, viewer, home, model, boxes, things, her):
        self.viewer, self.boxes, self.prints = viewer, boxes.astype(float), pictures() | PRINTS | {"floor": planks(home, things)}
        self.wide, self.deep, self.sides = float(home[0]), float(home[1]), []
        view, corners = viewer.renderer, [(x, y) for x in (-1, 1) for y in (-1, 1)]
        boxes = home[7 + 4 * int(home[5]) : 7 + 4 * int(home[4])].reshape(-1, 4), home[7 : 7 + 4 * int(home[5])].reshape(-1, 4)
        hides = lambda c: sum(
            tall * ((b[2] - b[0]) * (b[3] - b[1])) * max(((b[0] + b[2]) / self.wide - 1) * c[0] + ((b[1] + b[3]) / self.deep - 1) * c[1], 0)
            for tall, group in zip((TALL, 1.6 * ROOM), boxes, strict=True) for b in group
        )
        self.corner = min(corners, key=hides)
        x, y = self.corner
        lean = np.array([-0.5 * x, -0.87 * y]) if self.wide >= self.deep else np.array([-0.87 * x, -0.5 * y])
        self.angle = math.degrees(math.atan2(lean[1], lean[0]))
        sun = np.array([-0.5 * lean[0] + 0.35 * lean[1], -0.5 * lean[1] - 0.35 * lean[0], 1.1])
        view._sun_direction = sun / np.linalg.norm(sun)
        view.sky_upper = view.sky_lower = (0.8, 0.79, 0.77)
        view.ambient_sky, view.ambient_ground = (0.8, 0.83, 0.9), (0.6, 0.57, 0.53)
        view.diffuse_scale, view.exposure, view.shadow_radius, view.shadow_extents = 1.25, 1.0, 7.0, 16.0
        view.spotlight_enabled = False
        view.line_width = 2.0
        groups = {}
        floor = Piece("floor", (0, 0, -0.1), (self.wide, self.deep, 0))
        for piece in (*furnished(home, things), floor, *self.ruler()):
            groups.setdefault((piece.look, piece.side), []).append(piece)
        for (look, side), pieces in groups.items():
            mesh = self.pieces(f"/home/{look}{side}", pieces)
            if side >= 0:
                self.sides.append((side, mesh[2]))
        far = 150.0
        ground = np.array([(-far, -far, -0.1), (far, -far, -0.1), (far, far, -0.1), (-far, far, -0.1)])
        self.mesh("/home/ground", ground, np.tile((0, 0, 1), (4, 1)), [(0, 1, 2), (0, 2, 3)], "ground", ground[:, :2])
        lid = np.array([(0, 0, ROOM - 0.007), (0, self.deep, ROOM - 0.007), (self.wide, self.deep, ROOM - 0.007), (self.wide, 0, ROOM - 0.007)])
        self.mesh("/home/ceiling", lid, np.tile((0, 0, -1), (4, 1)), [(0, 1, 2), (0, 2, 3)], "ceiling")[2].cast_shadow = False
        self.words(home)
        self.moving = {}
        for name, (_, parts, _) in her.items():
            self.moving[name] = []
            for look in sorted({look for look, _ in parts}):
                mine = [mesh for k, mesh in parts if k == look]
                skip = np.cumsum([0, *(len(m[0]) for m in mine)])
                joined = [np.concatenate(x) for x in ([m[0] for m in mine], [m[1] for m in mine], [m[2] + k for m, k in zip(mine, skip, strict=False)])]
                self.moving[name].append(self.mesh(f"/her/{name}/{look}", *joined, look, mine[0][3] if LOOKS[look][3] else None, hidden=True))
        self.edges = outlines(model)
        rows = np.arange(model.shape_count) >= FIRST
        spot, size = model.shape_transform.numpy()[rows, :3], model.shape_scale.numpy()[rows] + 0.004
        self.mesh("/physics/home", *blocks(spot - size, spot + size, 0.0), "proof", hidden=True)
        self.proof = viewer.objects["/physics/home"]
        self.proof.opacity = 0.3
        half = SIDE * SLANT
        cone = np.array([(0, 0, 0), (1, -half, -half), (1, half, -half), (1, half, half), (1, -half, half)])
        self.cone, tris = cone, [(0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 1), (1, 3, 2), (1, 4, 3)]
        self.moving["cone"] = [self.mesh("/her/cone", cone, np.tile((0, 0, 1), (5, 1)), tris, "ink", hidden=True)]
        self.moving["cone"][0][2].backface_culling = False
        self.moving["marker"] = [self.mesh("/her/marker", *tube([(0, 0, 0.1), (0, 0, 0.45)], np.array([0, 0.005, 0.13, 0])[:, None, None]), "marker", hidden=True)]

    def mesh(self, name, points, normals, tris, look, uvs=None, hidden=False):
        color, rough, metal, how = LOOKS[look]
        array = lambda x, kind: wp.array(np.asarray(x, np.float32), dtype=kind)
        self.viewer.log_mesh(
            name, array(points, wp.vec3), wp.array(np.asarray(tris, np.int32).ravel(), dtype=wp.int32), array(normals, wp.vec3),
            None if uvs is None else array(uvs, wp.vec2), self.prints.get(how), hidden, color=color,
        )
        mesh = self.viewer.objects[name]
        mesh.material = (rough, metal, 0.0, float(how in self.prints))
        return name, look, mesh

    def pieces(self, name, pieces, hidden=False):
        low, high = (np.array([p[k] for p in pieces], float) for k in (1, 2))
        points, normals, tris = blocks(low, high, np.array([p.bevel for p in pieces]))
        return self.mesh(name, points, normals, tris, pieces[0].look, spread(points, low, high, LOOKS[pieces[0].look][3]), hidden)

    def ruler(self):
        """The home's real size, drawn on the ground like a plan, and one metre to compare with."""
        (x, y), z = self.corner, -0.1
        at_y = -0.5 if y < 0 else self.deep + 0.5
        at_x = -0.5 if x < 0 else self.wide + 0.5
        bar = lambda x0, x1, y0, y1, look="ink": Piece(look, (x0, y0, z), (x1, y1, z + 0.003))
        out = [bar(0, self.wide, at_y - 0.006, at_y + 0.006), bar(at_x - 0.006, at_x + 0.006, 0, self.deep)]
        out += [bar(e - 0.006, e + 0.006, at_y - 0.1, at_y + 0.1) for e in (0, self.wide)]
        out += [bar(at_x - 0.1, at_x + 0.1, e - 0.006, e + 0.006) for e in (0, self.deep)]
        start, line = (self.wide - 1 if x < 0 else 0), at_y + 0.55 * y
        return out + [bar(start + k / 4, start + k / 4 + 0.25, line - 0.03, line + 0.03, "paper" if k % 2 else "ink") for k in range(4)]

    def words(self, home):
        """The home's size, what the drawing leaves out and what the purple line is, written flat on the ground and the solid blocks."""
        x, y = self.corner
        at_y, at_x = (-0.5 if y < 0 else self.deep + 0.5), (-0.5 if x < 0 else self.wide + 0.5)
        tall, ahead, z = 0.1 + 0.025 * max(self.wide, self.deep), (0, -y), -0.095
        (ex, wx), (ey, wy) = (self.wide, -1) if x < 0 else (0, 1), (self.deep, -1) if y < 0 else (0, 1)
        signs = [(f"{self.wide:.2f} m", self.wide / 2, at_y, z, ahead, 0), (f"{self.deep:.2f} m", at_x, self.deep / 2, z, (-x, 0), 0)]
        signs.append(("1 m", ex + 0.5 * wx, at_y + y * (0.6 + tall / 2), z, ahead, 0))
        for k, text in enumerate(("Purple line: where she has been", "Near walls and ceiling left out to see in")):
            out = 0.4 + 0.7 * k * tall
            signs.append((text, ex + 1.3 * wx, at_y + y * (out + 0.2), z, ahead, wx) if self.wide > self.deep else (text, at_x + x * out, ey, z, (-x, 0), wy))
        for x0, y0, x1, y1 in home[7 : 7 + 4 * int(home[5])].reshape(-1, 4).astype(float):
            if min(x1 - x0, y1 - y0) > 0.55:
                signs.append(("solid", (x0 + x1) / 2, (y0 + y1) / 2, ROOM + 0.002, ahead, 0))
        font = ImageFont.load_default(84)
        for k, (text, u, v, z, ahead, side) in enumerate(signs):
            inside = z > 0
            dots = round(font.getlength(text)) + 50
            card = Image.new("RGB", (dots, 100), (84, 87, 94) if inside else (180, 177, 172))
            ImageDraw.Draw(card).text((dots / 2, 50), text, (205, 208, 212) if inside else (62, 54, 138) if "Purple" in text else (66, 70, 78), font, "mm")
            up, right = np.array((*ahead, 0.0)), np.array((ahead[1], -ahead[0], 0.0))
            size = tall * (0.7 if side or inside else 1)
            half, name = dots / 200 * size, f"sign{k}"
            middle = np.array((u, v, z)) + side * half * np.abs(right)
            self.prints[name], LOOKS[name] = np.array(card), ((1, 1, 1), 1, 0, name)
            corners = [middle + a * half * right + b * size / 2 * up for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            self.mesh(f"/home/{name}", corners, np.tile((0, 0, 1), (4, 1)), [(0, 1, 2), (0, 2, 3)], name, [(0, 0), (1, 0), (1, 1), (0, 1)])[2].cast_shadow = False

    def place(self, what, spots, size=1.0, color=None, solid=1.0):
        """Moves her parts from this side, so a busy graphics card never holds up the window."""
        frames = np.zeros((len(spots), 4, 4), np.float32)
        for frame, (at, turn) in zip(frames, spots, strict=True):
            frame[:3, :3] = np.array(wp.quat_to_matrix(turn)).reshape(3, 3).T * size
            frame[3] = *map(float, at), 1
        for name, look, mesh in self.moving[what]:
            tint = wp.array([color or LOOKS[look][0]] * len(spots), dtype=wp.vec3, device="cpu")
            if f"{name}/now" not in self.viewer.objects:
                rest = wp.array([wp.transform()] * len(spots), dtype=wp.transform)
                ones, coat = wp.array([wp.vec3(1.0)] * len(spots), dtype=wp.vec3), wp.array([wp.vec4(*mesh.material)] * len(spots), dtype=wp.vec4)
                self.viewer.log_instances(f"{name}/now", name, rest, ones, tint, coat, opacities=wp.array([solid] * len(spots), dtype=float))
            self.viewer.objects[f"{name}/now"].update_from_pinned(frames, len(spots), tint)

    def beam(self, eye, turn, far, color, path, aim):
        """The square cone her sensor really looks through, up to what it read or the first thing in the way, where she has been and the height she aims for."""
        ahead = np.array(wp.quat_rotate(turn, wp.vec3(far, 0.0, 0.0)))
        room = np.array([self.wide, self.deep, ROOM])
        far *= min(self.free(np.array(eye), ahead), *np.where(ahead > 0, room - eye, np.array(eye)) / np.maximum(np.abs(ahead), 1e-9))
        self.place("cone", [(eye, turn)], far, color, 0.16)
        tip = np.array([eye + wp.quat_rotate(turn, wp.vec3(*map(float, c * far))) for c in self.cone])
        way, (x, y, z) = np.array(path[-1500:]), path[-1]
        mark = np.array([(x - 0.12, y, aim), (x, y - 0.12, aim), (x, y, 0.0), (x + 0.12, y, aim), (x, y + 0.12, aim), (x, y, max(z, aim))])
        a = np.concatenate([tip[[0, 0, 0, 0, 1, 2, 3, 4]], mark[:3], way[:-1]])
        b = np.concatenate([tip[[1, 2, 3, 4, 2, 3, 4, 1]], mark[3:], way[1:]])
        tints = np.array([color] * 8 + [(0.2, 0.55, 0.3)] * 3 + [LOOKS["path"][0]] * (len(way) - 1))
        self.lines("/her/lines", a, b, tints)

    def physics(self, shown, at, turn):
        """Newton's own shapes laid over the furniture: the home's boxes here, hers drawn by Newton itself."""
        self.proof.hidden, self.viewer.show_collision = not shown, shown
        still, hers = self.edges
        edges = np.concatenate([still, hers @ np.array(wp.quat_to_matrix(turn)).reshape(3, 3).T + at]) if shown else np.zeros((1, 2, 3))
        self.lines("/physics/edges", edges[:, 0], edges[:, 1], np.tile(LOOKS["proof"][0], (len(edges), 1)))

    def lines(self, name, a, b, tints):
        self.viewer.log_lines(name, *(wp.array(x.astype(np.float32), dtype=wp.vec3) for x in (a, b, tints)))

    def cut_away(self):
        x, y = self.viewer.camera.pos[0], self.viewer.camera.pos[1]
        lean = 0.2 * max(self.viewer.camera.pos[2] - ROOM, 0)
        away = (x < lean, x > self.wide - lean, y < lean, y > self.deep - lean)
        for side, mesh in self.sides:
            mesh.hidden = bool(away[side])

    def aim(self, at, look, far):
        yaw, pitch = math.degrees(math.atan2(look[1], look[0])), math.degrees(math.asin(look[2]))
        self.viewer.set_camera(wp.vec3(*map(float, at - look * far)), pitch=pitch, yaw=yaw)

    def overview(self):
        yaw, pitch, camera = math.radians(self.angle), math.radians(-47), self.viewer.camera
        ahead = np.array([math.cos(yaw) * math.cos(pitch), math.sin(yaw) * math.cos(pitch), math.sin(pitch)])
        right = np.array([math.sin(yaw), -math.cos(yaw), 0])
        up, (x, y) = np.cross(right, ahead), self.corner
        reach = lambda size, way, by: (-0.1 - by * (way < 0), size + 0.1 + by * (way > 0))
        spots = [(a, b, c) for by, c in ((0, ROOM), (0.7, -0.1)) for a in reach(self.wide, x, by) for b in reach(self.deep, y, by)]
        spots = np.array(spots)
        tall = math.tan(math.radians(camera.fov / 2)) * 0.96
        wide, middle = tall * camera.width / camera.height, spots.mean(0)
        for _ in range(8):
            p = spots - middle
            far = max((np.abs(p @ right) / wide - p @ ahead).max(), (np.abs(p @ up) / tall - p @ ahead).max())
            depth = far + p @ ahead
            middle = middle + far / 2 * sum(axis * ((p @ axis / depth).max() + (p @ axis / depth).min()) for axis in (right, up))
        self.aim(middle, ahead, far)

    def free(self, at, way, wider=0.0):
        """How much of the way from here is clear of her home's boxes, from 0 to 1."""
        way = np.where(np.abs(way) < 1e-9, 1e-9, way)
        a, b = (self.boxes[:, :3] - (wider, wider, 0) - at) / way, (self.boxes[:, 3:] + (wider, wider, 0) - at) / way
        into, out = np.minimum(a, b).max(1), np.maximum(a, b).min(1)
        return min([1.0, *into[(into < out) & (into > 0)]])

    def follow(self, at, facing, snap, far=3.1, tilts=(34, 42, 50, 58, 66, 74, 82)):
        """Behind her and above the walls, tilting down just enough that nothing stands in the way."""
        for tilt in tilts:
            t = math.radians(tilt)
            back = np.array([-math.cos(facing) * math.cos(t), -math.sin(facing) * math.cos(t), math.sin(t)]) * far
            if self.free(at, back, 0.12) == 1:
                break
        self.eye = at + back if snap else self.eye + (at + back - self.eye) * 0.04
        self.gaze = at if snap else self.gaze + (at - self.gaze) * 0.12
        look = self.gaze - np.array([0, 0, 0.12]) - self.eye
        far = np.linalg.norm(look)
        self.aim(self.eye + look, look / far, far)
