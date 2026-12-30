"""How her home, her body and her sensor look in the live window. Looks only: nothing here touches the flying."""

import math
from typing import NamedTuple

import newton
import numpy as np
import warp as wp
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from belfy3d import ARM, HALF, HANGS, HUB, LONG, ROOM, SIDE, SLANT, TALL, WIDE, R

LOOKS = {
    "wall": ((0.83, 0.82, 0.79), 0.95, 0, "plaster"),
    "cut": ((0.27, 0.29, 0.32), 0.95, 0, None),
    "hatch": ((0.62, 0.64, 0.66), 0.95, 0, "hatch"),
    "trim": ((0.86, 0.85, 0.83), 0.7, 0, None),
    "floor": ((1, 1, 1), 0.75, 0, "floor"),
    "ground": ((0.71, 0.73, 0.75), 1, 0, "grid"),
    "oak": ((0.77, 0.62, 0.45), 0.7, 0, "wood"),
    "walnut": ((0.46, 0.33, 0.24), 0.65, 0, "wood"),
    "cream": ((0.84, 0.82, 0.77), 0.6, 0, None),
    "sage": ((0.53, 0.58, 0.52), 0.65, 0, None),
    "slate": ((0.36, 0.42, 0.47), 0.65, 0, None),
    "steel": ((0.66, 0.68, 0.7), 0.42, 0.75, None),
    "dark": ((0.12, 0.125, 0.135), 0.45, 0, None),
    "ink": ((0.3, 0.33, 0.37), 1, 0, None),
    "paper": ((0.9, 0.9, 0.89), 0.9, 0, None),
    "foil": ((0.8, 0.79, 0.86), 0.33, 1, None),
    "film": ((0.62, 0.57, 0.8), 0.45, 0, None),
    "board": ((0.1, 0.36, 0.22), 0.5, 0, None),
    "proof": ((0.93, 0.36, 0.1), 1, 0, None),
    "servo": ((0.16, 0.3, 0.6), 0.4, 0, None),
}
SPINES = {
    "brick": (0.56, 0.37, 0.32), "sand": (0.74, 0.67, 0.55), "teal": (0.4, 0.51, 0.52), "navy": (0.31, 0.36, 0.45),
    "moss": (0.49, 0.51, 0.41), "bone": (0.84, 0.82, 0.76), "ash": (0.57, 0.57, 0.58),
}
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
        if self.side == 0:
            low, high = (self.x1 - y1, self.y0 + x0), (self.x1 - y0, self.y0 + x1)
        elif self.side == 1:
            low, high = (self.x0 + y0, self.y0 + x0), (self.x0 + y1, self.y0 + x1)
        elif self.side == 2:
            low, high = (self.x0 + x0, self.y1 - y1), (self.x0 + x1, self.y1 - y0)
        else:
            low, high = (self.x0 + x0, self.y0 + y0), (self.x0 + x1, self.y0 + y1)
        self.out.append(Piece(look, (*low, z0), (*high, z1), self.k, bevel=bevel))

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


def furnished(home):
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
        out.append(Piece("hatch" if solid else "cut", (*low, ROOM - 0.006), (*high, ROOM - 0.002 * solid), k))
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
    y, x = np.mgrid[:256, :256]
    out["hatch"] = paint(np.where((x + y) % 64 < 5, 0.72, 0.98))
    return out


def planks(home):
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
    draw.rectangle((0, 0, shade.width - 1, shade.height - 1), outline=255, width=3)
    soft = shade.filter(ImageFilter.GaussianBlur(9)).resize((x.size, y.size), Image.Resampling.BICUBIC)
    light = (1 + 0.055 * tone + 0.03 * line) * np.where(seam, 0.72, 1) * (1 - 0.5 * np.asarray(soft) / 255)
    return paint(light, (0.7, 0.595, 0.48))[::-1]


def balloon():
    """A foil balloon as wide and as tall as the simulator's, with the puckers and flat rim a sealed edge makes."""
    up, around = np.meshgrid(np.linspace(-1, 1, 65), np.linspace(0, 2 * np.pi, 289), indexing="ij")
    tilt = np.sign(up) * np.abs(up) ** 1.5 * np.pi / 2
    fold = 0.5 + 0.5 * np.cos(26 * around + 1.3 * np.sin(5 * around))
    pull = 1 - 0.012 - 0.036 * np.exp(-np.abs(tilt) / 0.24) * fold
    p = np.stack([R * np.cos(tilt) * pull * np.cos(around), R * np.cos(tilt) * pull * np.sin(around), HALF * np.sin(tilt) * (1 - 0.03 * np.exp(-np.abs(tilt) / 0.3) * fold)], -1)
    n = np.cross(np.gradient(p, axis=1), np.gradient(p, axis=0))
    n[:, [0, -1]] = n[:, [0]] + n[:, [-1]]
    n[0], n[-1] = (0, 0, -1), (0, 0, 1)
    a = (np.arange(64)[:, None] * 289 + np.arange(288)).ravel()
    tris = np.concatenate([np.stack([a, a + 1, a + 290], 1), np.stack([a, a + 290, a + 289], 1)])
    turn = np.linspace(0, 2 * np.pi, 145)
    rim = np.array([(r * np.cos(t), r * np.sin(t), z) for z in (0.001, -0.001) for r in (0.94 * R, R) for t in turn])
    b = np.arange(144)
    flat = [np.stack([b, b + 145, b + 146], 1), np.stack([b, b + 146, b + 1], 1)]
    flat = np.concatenate([*flat, *(f[:, ::-1] + 290 for f in flat)])
    normals = np.concatenate([(n / np.linalg.norm(n, axis=2, keepdims=True)).reshape(-1, 3), np.repeat([(0, 0, 1), (0, 0, -1)], 290, 0)])
    return np.concatenate([p.reshape(-1, 3), rim]), normals, np.concatenate([tris, flat + p.shape[0] * p.shape[1]])


def body():
    """The parts under her, where the simulator puts them. Sizes in metres."""
    z, nose = -HANGS, -0.3
    return [
        Piece("paper", (-0.05, -0.03, z + 0.012), (0.05, 0.03, z + 0.02)),
        Piece("dark", (-0.004, -ARM, z - 0.003), (0.004, ARM, z + 0.003)),
        Piece("dark", (0.0, -0.003, z + 0.003), (R - 0.004, 0.003, z + 0.009)),
        Piece("dark", (R - 0.01, -0.003, z + 0.003), (R - 0.004, 0.003, nose + 0.004)),
        Piece("board", (-0.0255, -0.0105, z + 0.009), (0.0255, 0.0105, z + 0.012)),
        Piece("steel", (0.004, -0.006, z + 0.005), (0.02, 0.006, z + 0.009)),
        Piece("dark", (-0.014, -0.005, z + 0.006), (-0.004, 0.005, z + 0.009)),
        Piece("steel", (-0.046, -0.0085, z + 0.002), (-0.03, 0.0085, z + 0.012)),
        Piece("servo", (-0.01, ARM - 0.012, z - 0.009), (0.013, ARM + 0.004, z + 0.012)),
        Piece("servo", (-0.01, -ARM - 0.004, z - 0.009), (0.013, -ARM + 0.012, z + 0.012)),
        Piece("board", (R - 0.004, -0.0127, nose - 0.0127), (R - 0.002, 0.0127, nose + 0.0127)),
        Piece("dark", (R - 0.002, -0.0025, nose - 0.0015), (R, 0.0025, nose + 0.0015)),
    ]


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


def flipper():
    tip = -HUB - LONG
    rods = [Piece("dark", (-0.0025, y - 0.002, tip), (0.0025, y + 0.002, -HUB)) for y in (-WIDE / 2 + 0.002, WIDE / 2 - 0.002)]
    rods += [Piece("dark", (-0.0025, -WIDE / 2, z - 0.002), (0.0025, WIDE / 2, z + 0.002)) for z in (-HUB, tip + 0.002)]
    return [*rods, Piece("dark", (-0.003, -0.006, -HUB), (0.003, 0.006, 0.004)), Piece("film", (-0.0008, -WIDE / 2, tip), (0.0008, WIDE / 2, -HUB))]


class Scene:
    def __init__(self, viewer, home, model):
        self.viewer, self.home, self.prints = viewer, home, pictures() | {"floor": planks(home)}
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
        view.sky_upper = view.sky_lower = (0.79, 0.805, 0.82)
        view.ambient_sky, view.ambient_ground = (0.94, 0.95, 0.98), (0.66, 0.64, 0.61)
        view.diffuse_scale, view.exposure, view.shadow_radius, view.shadow_extents = 0.95, 1.0, 5.0, 16.0
        view.spotlight_enabled = False
        view.line_width = 2.0
        groups = {}
        floor = Piece("floor", (0, 0, -0.1), (self.wide, self.deep, 0))
        for piece in (*furnished(home), floor, *self.ruler()):
            groups.setdefault((piece.look, piece.side), []).append(piece)
        for (look, side), pieces in groups.items():
            mesh = self.pieces(f"/home/{look}{side}", pieces)
            if side >= 0:
                self.sides.append((side, mesh[2]))
        far = 150.0
        ground = np.array([(-far, -far, -0.1), (far, -far, -0.1), (far, far, -0.1), (-far, far, -0.1)])
        self.mesh("/home/ground", ground, np.tile((0, 0, 1), (4, 1)), [(0, 1, 2), (0, 2, 3)], "ground", ground[:, :2])
        self.words()
        self.moving = {"balloon": [self.mesh("/her/foil", *balloon(), "foil", hidden=True)]}
        for name, pieces in (("body", body()), ("flipper", flipper())):
            looks = {p.look for p in pieces}
            self.moving[name] = [self.pieces(f"/her/{name}/{look}", [p for p in pieces if p.look == look], True) for look in sorted(looks)]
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

    def words(self):
        x, y = self.corner
        at_y, at_x = (-0.5 if y < 0 else self.deep + 0.5), (-0.5 if x < 0 else self.wide + 0.5)
        scale = 0.1 + 0.025 * max(self.wide, self.deep)
        signs = [(f"{self.wide:.2f} m", self.wide / 2, at_y, (0, -y)), (f"{self.deep:.2f} m", at_x, self.deep / 2, (-x, 0))]
        signs.append(("1 m", self.wide - 0.5 if x < 0 else 0.5, at_y + 0.55 * y + y * (0.05 + scale / 2), (0, -y)))
        for k, (text, u, v, ahead) in enumerate(signs):
            card = Image.new("RGB", (420, 100), (177, 182, 187))
            ImageDraw.Draw(card).text((210, 50), text, (72, 80, 90), ImageFont.load_default(84), "mm")
            up, right = np.array((*ahead, 0.0)), np.array((ahead[1], -ahead[0], 0.0))
            tall, long = scale / 2 * up, 4.2 * scale / 2 * right * (0.6 if k == 2 else 1)
            middle, name = np.array((u, v, -0.095)), f"sign{k}"
            if k == 2:
                card = card.crop((84, 0, 336, 100))
            self.prints[name], LOOKS[name] = np.array(card), ((1, 1, 1), 1, 0, name)
            corners = [middle - long - tall, middle + long - tall, middle + long + tall, middle - long + tall]
            self.mesh(f"/home/{name}", corners, np.tile((0, 0, 1), (4, 1)), [(0, 1, 2), (0, 2, 3)], name, [(0, 0), (1, 0), (1, 1), (0, 1)])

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
        tints = np.array([color] * 8 + [(0.2, 0.55, 0.3)] * 3 + [(0.33, 0.3, 0.62)] * (len(way) - 1))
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
        n, way = int(self.home[4]), np.where(np.abs(way) < 1e-9, 1e-9, way)
        rows, tall = self.home[7 : 7 + 4 * n].reshape(-1, 4).astype(float), np.where(np.arange(n) < int(self.home[5]), ROOM, TALL)
        a, b = (np.c_[rows[:, :2] - wider, np.zeros(n)] - at) / way, (np.c_[rows[:, 2:] + wider, tall] - at) / way
        into, out = np.minimum(a, b).max(1), np.maximum(a, b).min(1)
        return min([1.0, *into[(into < out) & (into > 0)]])

    def follow(self, at, facing, snap):
        """Behind her and above the walls, tilting down just enough that nothing stands in the way."""
        for tilt in (34, 42, 50, 58, 66, 74, 82):
            t = math.radians(tilt)
            back = np.array([-math.cos(facing) * math.cos(t), -math.sin(facing) * math.cos(t), math.sin(t)]) * 3.1
            if self.free(at, back, 0.12) == 1:
                break
        self.eye = at + back if snap else self.eye + (at + back - self.eye) * 0.04
        self.gaze = at if snap else self.gaze + (at - self.gaze) * 0.12
        look = self.gaze - np.array([0, 0, 0.12]) - self.eye
        far = np.linalg.norm(look)
        self.aim(self.eye + look, look / far, far)
