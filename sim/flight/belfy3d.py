"""Belfy in full 3D inside NVIDIA's Newton engine: height, nod, roll, floor and ceiling.

Her sizes, chip and sensor come from body.json.
flat=True locks height and nod, so she can be compared with our flat simulator, fly.cu.
furniture=1 adds a sofa, tables, a TV and a bed at guessed heights. The exam leaves it off, so its scores stay the same.
"""

import json
import math
from pathlib import Path

import newton
import numpy as np
import warp as wp

HERE = Path(__file__).resolve().parent
B = {k: v["value"] for k, v in json.loads((HERE / "body.json").read_text(encoding="utf-8")).items() if k != "about"}
IDLE, FORWARD, BACK, LEFT, RIGHT = range(5)
DT, NOTHING, G, ROOM, TALL = 0.1, 9.999, 9.81, 2.4, 1.9
R, LONG, WIDE, HUB, ARM, SWING = (B[k] for k in ("radius", "long", "wide", "hub", "arm", "swing"))
STRIP, SLANT, SIDE, DRAG_AT = WIDE / math.sqrt(12), math.tan(B["corner"]), math.sqrt(0.5), B["drag_at"]
DISC = 2 * 1.3 * 0.6 * 3.87 * math.sqrt(1.5e-5) * R**4
PARTS, HANGS, HALF, AIR_KG, EYE = 0.041, 0.345, 0.1625, 0.131, -0.3
DEEP, RIGHTING, DAMP, FROM_ABOVE, FLOOR_SHINE = HANGS + 0.16, PARTS * G * HANGS, 0.12, 0.17, 0.4
NEAR, PHOTONS, WHITE, SPADS, TARGET = (B[k] for k in ("near_m", "photons", "white", "spads", "target"))
STRAY_FLOOR, LEAST, GATE, STILL, SHOT, STRAY = (B[k] for k in ("floor", "least", "gate_m", "still_mm", "shot", "stray"))
FEELS = ["mass", "cda", "crawl", "inertia", "yaw", "plate", "give", "fold", "strength", "smudge", "light", "glare", "gain", "offset", "edge", "jitter"]
SHARE, BEAT, TRIM, LAYERS, CLOCK, LOOKS_DOWN = range(6)

LOW = {
    "sofa": (1.7, 0.85, ((0, 1.7, 0, 0.85, 0, 0.42), (0, 1.7, 0, 0.24, 0.42, 0.85), (0, 0.16, 0.24, 0.85, 0.42, 0.62), (1.54, 1.7, 0.24, 0.85, 0.42, 0.62))),
    "coffee": (0.9, 0.5, ((0, 0.9, 0, 0.5, 0.37, 0.42), (0.06, 0.1, 0.04, 0.46, 0, 0.37), (0.8, 0.84, 0.04, 0.46, 0, 0.37))),
    "table": (1.2, 0.75, ((0, 1.2, 0, 0.75, 0.71, 0.75), (0.08, 0.13, 0.06, 0.69, 0, 0.71), (1.07, 1.12, 0.06, 0.69, 0, 0.71))),
    "bench": (0.95, 0.32, ((0, 0.95, 0, 0.32, 0.41, 0.45), (0.06, 0.1, 0.03, 0.29, 0, 0.41), (0.85, 0.89, 0.03, 0.29, 0, 0.41))),
    "tv": (1.4, 0.38, ((0, 1.4, 0, 0.38, 0, 0.45), (0.15, 1.25, 0.14, 0.19, 0.45, 1.1))),
    "bed": (1.4, 2.0, ((0, 1.4, 0.05, 2.0, 0, 0.55), (0, 1.4, 0, 0.05, 0, 1.0))),
}


def lay(box, side, x0, x1, y0, y1):
    """From a thing's own back left corner to the home. side is where its front looks: 0 is -x, 1 is +x, 2 is -y, 3 is +y."""
    if side == 0:
        return box[2] - y1, box[1] + x0, box[2] - y0, box[1] + x1
    if side == 1:
        return box[0] + y0, box[1] + x0, box[0] + y1, box[1] + x1
    if side == 2:
        return box[0] + x0, box[3] - y1, box[0] + x1, box[3] - y0
    return box[0] + x0, box[1] + y0, box[0] + x1, box[1] + y1


def low_things(home, start):
    """Low furniture where the floor is free and she doesn't start: (name, footprint, side). Sofa and table in the biggest room, bed in the next."""
    taken = home[7 : 7 + 4 * int(home[4])].reshape(-1, 4).astype(float)
    doors = home[152:164].reshape(-1, 4).astype(float)
    doors = np.vstack([doors[doors[:, 2] > doors[:, 0]] + (-0.6, -0.6, 0.6, 0.6), (*start[:2] - 0.3, *start[:2] + 0.3)])
    rooms = home[127:147].reshape(-1, 4)[home[147:152] >= 0].astype(float)
    rooms = rooms[np.argsort(-np.prod(rooms[:, 2:] - rooms[:, :2], axis=1), kind="stable")]
    dice, out = np.random.default_rng(np.round(home * 100).astype(np.int64) + 1000), []

    def fits(box, room, gap):
        near = lambda rows, by: ((box[0] < rows[:, 2] + by) & (box[2] > rows[:, 0] - by) & (box[1] < rows[:, 3] + by) & (box[3] > rows[:, 1] - by)).any()
        inside = box[0] >= room[0] and box[1] >= room[1] and box[2] <= room[2] and box[3] <= room[3]
        return inside and not near(taken, 0.03) and not near(doors, 0) and not (out and near(np.array([b for _, b, _ in out]), gap))

    def put(name, room, sides=(0, 1, 2, 3), at_wall=True):
        w, d, _ = LOW[name]
        spots = []
        for side in sides:
            sx, sy = (d, w) if side < 2 else (w, d)
            xs, ys = (np.arange(room[k] + 0.02, room[k + 2] - size - 0.01, 0.1) for k, size in ((0, sx), (1, sy)))
            if at_wall and side < 2:
                xs = [room[2] - d - 0.02 if side == 0 else room[0] + 0.02]
            elif at_wall:
                ys = [room[3] - d - 0.02 if side == 2 else room[1] + 0.02]
            boxes = [(x, y, x + sx, y + sy) for x in xs for y in ys]
            spots += [(box, side) for box in boxes if fits(lay(box, side, 0, w, 0, d + 0.6 * at_wall), room, 0.4)]
        if spots:
            box, side = spots[dice.integers(len(spots))]
            out.append((name, box, side))
            return box, side

    def beside(name, box, side, x, y, room):
        w, d, _ = LOW[name]
        spot = lay(box, side, x, x + w, y, y + d)
        if fits(spot, room, 0.1):
            out.append((name, spot, side))

    for room, names in zip(rooms, (("sofa", "tv", "table"), ("bed",), ("table",), ("bed",)), strict=False):
        for name in names:
            found = put(name, room, at_wall=name != "table")
            if found and name == "sofa":
                beside("coffee", *found, 0.4, 1.2, room)
            elif found and name == "table":
                beside("bench", *found, 0.125, 0.87, room)
                beside("bench", *found, 0.125, -0.44, room)
    return out


@wp.struct
class Body:
    mass: wp.array[float]
    cda: wp.array[float]
    crawl: wp.array[float]
    inertia: wp.array[float]
    yaw: wp.array[float]
    plate: wp.array[float]
    give: wp.array[float]
    fold: wp.array[float]
    strength: wp.array[float]
    smudge: wp.array[float]
    light: wp.array[float]
    glare: wp.array[float]
    gain: wp.array[float]
    offset: wp.array[float]
    edge: wp.array[float]
    jitter: wp.array[float]


@wp.func
def stroke(swept: float, along: float, fold: float, part: float, beat: float):
    if wp.abs(swept) < 1e-4:
        return -along * wp.abs(along) * wp.where(along > 0.0, fold, 1.0) * LONG
    square = swept * swept
    wind = along * (1.0 - square / 6.0 + square * square * 7.0 / 360.0)
    rate = 2.0 * swept * beat / part
    tip = rate * (HUB + LONG) - wind
    root = rate * HUB - wind
    outer = wp.where(tip < 0.0, fold, 1.0) * wp.abs(tip * tip * tip)
    inner = wp.where(root < 0.0, fold, 1.0) * wp.abs(root * root * root)
    return (outer - inner) / (3.0 * rate) * (1.0 - square / 6.0)


@wp.kernel
def push(
    q: wp.array[wp.transform],
    qd: wp.array[wp.spatial_vector],
    flaps: wp.array[wp.vec2],
    wind: wp.array[wp.vec3],
    gust: wp.array[wp.vec3],
    b: Body,
    low: wp.array[float],
    aim: wp.array[float],
    knobs: wp.array[float],
    later: float,
    flat: bool,
    f: wp.array[wp.spatial_vector],
):
    i = wp.tid()
    turn = wp.transform_get_rotation(q[i])
    nose = wp.quat_rotate(turn, wp.vec3(1.0, 0.0, 0.0))
    left = wp.quat_rotate(turn, wp.vec3(0.0, 1.0, 0.0))
    up = wp.quat_rotate(turn, wp.vec3(0.0, 0.0, 1.0))
    v = wp.spatial_top(qd[i]) - wind[i] - gust[i] * later
    w = wp.spatial_bottom(qd[i])
    share = knobs[SHARE]
    beat = knobs[BEAT]
    phase = (knobs[CLOCK] + later) * beat
    quick = phase - wp.floor(phase) < share
    lost = b.give[i] * (flaps[i][0] + flaps[i][1]) / 2.0
    force = wp.vec3(0.0)
    twist = wp.vec3(0.0)
    for s in range(2):
        side = wp.where(s == 0, 1.0, -1.0)
        swept = SWING * (wp.where(s == 0, flaps[i][0], flaps[i][1]) - lost)
        for t in range(2):
            spot = left * (side * (ARM + wp.where(t == 0, -STRIP, STRIP))) - up * (DEEP - low[i])
            along = wp.dot(v + wp.cross(w, spot), nose)
            fast = stroke(swept, along, b.fold[i], share, beat)
            slow = stroke(swept, along, b.fold[i], share - 1.0, beat)
            one = wp.where(flat, share * fast + (1.0 - share) * slow, wp.where(quick, fast, slow))
            pushed = nose * (0.3 * b.plate[i] * WIDE * one)
            force += pushed
            twist += wp.cross(spot, pushed)
    middle = up * low[i]
    passing = v + wp.cross(w, middle)
    rise = up * wp.dot(passing, up)
    slows = 0.6 * DRAG_AT / (DRAG_AT + b.crawl[i]) * (wp.length(passing) + b.crawl[i])
    drag = -((passing - rise) * b.cda[i] + rise * FROM_ABOVE) * slows
    carried = drag + gust[i] * b.mass[i]
    force += carried
    twist += wp.cross(middle, carried) - up * (b.yaw[i] * DISC * w[2] * wp.sqrt(wp.abs(w[2])))
    if flat:
        f[i] = wp.spatial_vector(wp.vec3(force[0], force[1], 0.0), wp.vec3(0.0, 0.0, twist[2]))
        return
    rock = b.mass[i] * HALF * HALF + 0.5 * b.inertia[i] + PARTS * HANGS * HANGS
    twist += wp.cross(up, wp.vec3(0.0, 0.0, 1.0)) * RIGHTING
    twist -= (w - up * wp.dot(w, up)) * (DAMP * 2.0 * wp.sqrt(RIGHTING * rock))
    height = wp.transform_get_translation(q[i])[2]
    force += wp.vec3(0.0, 0.0, knobs[TRIM] - knobs[LAYERS] * (height - aim[i]))
    f[i] = wp.spatial_vector(force, twist)


@wp.kernel
def hold_level(q: wp.array[wp.transform], qd: wp.array[wp.spatial_vector], aim: wp.array[float]):
    i = wp.tid()
    at = wp.transform_get_translation(q[i])
    turn = wp.transform_get_rotation(q[i])
    way = wp.quat_rotate(turn, wp.vec3(1.0, 0.0, 0.0))
    level = wp.quat_from_axis_angle(wp.vec3(0.0, 0.0, 1.0), wp.atan2(way[1], way[0]))
    q[i] = wp.transform(wp.vec3(at[0], at[1], aim[i]), level)
    qd[i] = wp.spatial_vector(wp.vec3(qd[i][0], qd[i][1], 0.0), wp.vec3(0.0, 0.0, qd[i][5]))


@wp.func
def leaves(at: float, way: float, high: float):
    return wp.max(-at / way, (high - at) / way)


@wp.kernel
def one_ray(
    q: wp.array[wp.transform],
    homes: wp.array2d[float],
    shine: wp.array2d[float],
    b: Body,
    knobs: wp.array[float],
    high: int,
    count: wp.array[int],
    low: wp.array2d[wp.vec3],
    top: wp.array2d[wp.vec3],
    rays: wp.array2d[wp.vec4],
):
    i, r = wp.tid()
    turn = wp.transform_get_rotation(q[i])
    dip = knobs[LOOKS_DOWN]
    at = wp.transform_point(q[i], wp.vec3(R - 0.001, 0.0, EYE))
    off = SIDE * ((2.0 * float(r % 27) + 1.0) / 27.0 - 1.0)
    tip = SIDE * ((2.0 * float(r // 27) + 1.0) / float(high) - 1.0)
    spread = wp.where(high == 1, SIDE * SIDE / 3.0, tip * tip)
    d = wp.normalize(wp.vec3(1.0, off * SLANT, tip * SLANT))
    d = wp.vec3(d[0] * wp.cos(dip) + d[2] * wp.sin(dip), d[1], d[2] * wp.cos(dip) - d[0] * wp.sin(dip))
    d = wp.quat_rotate(turn, d)
    dx = wp.where(wp.abs(d[0]) < 1e-9, 1e-9, d[0])
    dy = wp.where(wp.abs(d[1]) < 1e-9, 1e-9, d[1])
    dz = wp.where(wp.abs(d[2]) < 1e-9, 1e-9, d[2])
    across = leaves(at[0], dx, homes[i, 0])
    along = leaves(at[1], dy, homes[i, 1])
    rise = leaves(at[2], dz, ROOM)
    far = wp.min(across, along)
    square = wp.where(across < along, wp.abs(dx), wp.abs(dy))
    lit = wp.where(across < along, wp.where(dx > 0.0, shine[i, 1], shine[i, 0]), wp.where(dy > 0.0, shine[i, 3], shine[i, 2]))
    if rise < far:
        far = rise
        square = wp.abs(dz)
        lit = wp.where(dz > 0.0, shine[i, 0], FLOOR_SHINE)
    for k in range(count[i]):
        a = (low[i, k][0] - at[0]) / dx
        c = (top[i, k][0] - at[0]) / dx
        e = (low[i, k][1] - at[1]) / dy
        g = (top[i, k][1] - at[1]) / dy
        h = (low[i, k][2] - at[2]) / dz
        j = (top[i, k][2] - at[2]) / dz
        in_x = wp.min(a, c)
        in_y = wp.min(e, g)
        in_z = wp.min(h, j)
        near = wp.max(wp.max(in_x, in_y), in_z)
        if near <= wp.min(wp.min(wp.max(a, c), wp.max(e, g)), wp.max(h, j)) and near >= 0.0 and near < far:
            far = near
            square = wp.where(in_z == near, wp.abs(dz), wp.where(in_x > in_y, wp.abs(dx), wp.abs(dy)))
            lit = shine[i, 4 + k]
    share = 1.0 - b.edge[i] * (off * off + spread)
    close = wp.max(far, NEAR)
    back = PHOTONS * b.strength[i] * lit * square * share / (close * close)
    rays[i, r] = wp.vec4(share, back, far, lit)


@wp.kernel
def nose_sees(rays: wp.array2d[wp.vec4], b: Body, saw: wp.array[wp.vec2]):
    i = wp.tid()
    view = wp.float32(0.0)
    signal = wp.float32(0.0)
    pull = wp.float32(0.0)
    glow = wp.float32(0.0)
    for r in range(rays.shape[1]):
        ray = rays[i, r]
        view += ray[0]
        signal += ray[1]
        pull += ray[1] * ray[2]
        glow += ray[3] * ray[0]
    pull = pull / view
    signal = signal / view + b.smudge[i]
    sun = b.light[i] * glow / view / WHITE
    dim = signal * wp.min(SPADS, TARGET / (signal + STRAY_FLOOR + sun)) < LEAST
    if dim or signal < LEAST / SPADS + b.glare[i] * sun or pull / signal > GATE:
        saw[i] = wp.vec2(NOTHING, 0.0)
        return
    metres = pull / signal * (1.0 + b.gain[i]) + b.offset[i]
    wobble = wp.sqrt(STILL * STILL + SHOT * (signal + STRAY * (STRAY_FLOOR + sun)) / (signal * signal)) / 1000.0
    saw[i] = wp.where(metres > 0.0, wp.vec2(metres, b.jitter[i] * wobble), wp.vec2(0.0, 0.0))


class Brain:
    """The saved brain, 40 numbers in and one of 5 moves out, with nothing but numpy."""

    def __init__(self, path, n):
        layers = json.loads(Path(path).read_text())["layers"]
        self.w = {k: np.array(v, np.float32) for k, v in layers.items()}
        self.kept = self.inside = np.zeros((n, 128), np.float32)

    def think(self, looks):
        w, squash = self.w, lambda x: 1 / (1 + np.exp(-x))
        eye = np.tanh(np.clip(looks, -5, 5) @ w["eye.weight"].T + w["eye.bias"])
        gates = eye @ w["cell.weight_ih"].T + w["cell.bias_ih"] + self.kept @ w["cell.weight_hh"].T + w["cell.bias_hh"]
        take, keep, fresh, out = np.split(gates, 4, 1)
        self.inside = squash(keep) * self.inside + squash(take) * np.tanh(fresh)
        self.kept = squash(out) * np.tanh(self.inside)
        return (np.concatenate([eye, self.kept], 1) @ w["will.weight"].T + w["will.bias"]).argmax(1)


def solids(home, things):
    """Every box in her way, lowest corner then highest: walls, 1.9 m furniture, then the low things."""
    n, walls = int(home[4]), int(home[5])
    rows = [(*b[:2], 0, *b[2:], ROOM if k < walls else TALL) for k, b in enumerate(home[7 : 7 + 4 * n].reshape(-1, 4))]
    for name, box, side in things:
        for x0, x1, y0, y1, z0, z1 in LOW[name][2]:
            a, b, c, d = lay(box, side, x0, x1, y0, y1)
            rows.append((a, b, z0, c, d, z1))
    return np.array(rows, np.float32).reshape(-1, 6)


def furnish(b, home, boxes, cfg):
    wide, deep, walls = float(home[0]), float(home[1]), int(home[5])
    clear = cfg.copy()
    clear.is_visible = False
    rows = [(-0.1, -0.1, 0, deep + 0.1), (wide, -0.1, wide + 0.1, deep + 0.1), (0, -0.1, wide, 0), (0, deep, wide, deep + 0.1)]
    rows = [(*side, 0, ROOM, clear, (0.9, 0.88, 0.95)) for side in rows]
    rows += [(0, 0, wide, deep, -0.1, 0, cfg, (0.93, 0.9, 0.84)), (0, 0, wide, deep, ROOM, ROOM + 0.1, clear, (1.0, 1.0, 1.0))]
    for k, (x0, y0, z0, x1, y1, z1) in enumerate(boxes):
        rows.append((x0, y0, x1, y1, z0, z1, cfg, (0.72, 0.68, 0.84) if k < walls else (0.8, 0.62, 0.45)))
    for x0, y0, x1, y1, z0, z1, how, color in rows:
        middle = wp.vec3(float(x0 + x1) / 2, float(y0 + y1) / 2, float(z0 + z1) / 2)
        half = {"hx": float(x1 - x0) / 2, "hy": float(y1 - y0) / 2, "hz": float(z1 - z0) / 2}
        b.add_shape_box(-1, xform=wp.transform(middle, wp.quat_identity()), **half, cfg=how, color=color)


class Dice:
    """Random numbers for a run shared by several brains. Each brain's block gets what a run of its own, from the same seed, would draw."""

    def __init__(self, seed, parts):
        self.one, self.parts = np.random.default_rng(seed), parts

    def random(self, n):
        return np.tile(self.one.random(n // self.parts), self.parts)

    def standard_normal(self, shape):
        many, n = shape
        return np.tile(self.one.standard_normal((many, n // self.parts)), (1, self.parts))


class Belfys:
    """One Belfy for each row of the saved exam: her home, her start and her own drawn body.

    parts splits the run into that many equal blocks of rows, one per brain. Each block gets the random numbers a run of its own would get.
    """

    def __init__(self, rows, flat=False, seed=0, parts=1, substeps=10, height=1.4, air=0.0, high=7, open_air=False, furniture=0, **fixed):
        wp.config.quiet = True
        share, self.rest = (fixed.pop(name, B[name]) for name in ("share", "rest"))
        saved = np.load(HERE / "homes_score_0.71.npz")
        self.rows, self.n, self.flat, self.air = np.asarray(rows), len(rows), flat, air
        self.home = saved["home"][self.rows]
        self.exam = {k[5:]: saved[k][self.rows] for k in saved.files if k.startswith("exam_")}
        self.exam |= {k: np.full(self.n, v, np.float32) for k, v in ({"missed": B["missed"]} | fixed).items()}
        if open_air:
            self.home = self.home * 0
            self.home[:, :2] = 200
            self.exam["start"] = np.tile(np.float32([100, 100, 0, 0]), (self.n, 1))
        n, exam, self.dice = self.n, self.exam, Dice(seed, parts)
        self.things = [low_things(home, start) if furniture else [] for home, start in zip(self.home, exam["start"], strict=True)]
        self.boxes = [solids(home, things) for home, things in zip(self.home, self.things, strict=True)]
        low = PARTS * HANGS / exam["mass"]
        rock = exam["mass"] * HALF**2 + 0.5 * exam["inertia"] + PARTS * HANGS**2 - exam["mass"] * low**2
        cfg = newton.ModelBuilder.ShapeConfig(density=0.0, mu=0.0, mu_torsional=0.0, mu_rolling=0.0, gap=0.02)
        belly = cfg.copy()
        belly.is_visible = False
        whole = newton.ModelBuilder(gravity=(0.0, 0.0, 0.0))
        for i in range(n):
            x, y, facing, _ = map(float, exam["start"][i])
            one = newton.ModelBuilder(gravity=(0.0, 0.0, 0.0))
            seal = one.add_body(
                xform=wp.transform(wp.vec3(x, y, height), wp.quat_from_axis_angle(wp.vec3(0.0, 0.0, 1.0), facing)),
                mass=float(exam["mass"][i]),
                com=wp.vec3(0.0, 0.0, -float(low[i])),
                inertia=wp.mat33(np.diag([rock[i], rock[i], exam["inertia"][i]]).astype(np.float32)),
                lock_inertia=True,
            )
            for z, color in ((HALF, (0.78, 0.74, 0.93)), (-HALF, (0.7, 0.66, 0.9))):
                at = wp.transform(wp.vec3(0.0, 0.0, z), wp.quat_identity())
                one.add_shape_ellipsoid(seal, xform=at, rx=R, ry=R, rz=HALF, cfg=cfg, color=color)
            at = wp.transform(wp.vec3(0.0, 0.0, -HANGS - 0.115), wp.quat_identity())
            one.add_shape_box(seal, xform=at, hx=0.03, hy=0.05, hz=0.115, cfg=belly)
            furnish(one, self.home[i], self.boxes[i], cfg)
            whole.add_world(one)
        self.model = whole.finalize()
        self.pipe = newton.CollisionPipeline(self.model, broad_phase="explicit", rigid_contact_max=max(24 * n, 1000))
        self.contacts = self.pipe.contacts()
        self.solver = newton.solvers.SolverXPBD(self.model, iterations=2)
        self.now, self.then, self.control = self.model.state(), self.model.state(), self.model.control()
        self.body = Body()
        for name in FEELS:
            setattr(self.body, name, wp.array(exam[name], dtype=float))
        self.flaps, self.wind, self.gust = wp.zeros(n, dtype=wp.vec2), wp.zeros(n, dtype=wp.vec3), wp.zeros(n, dtype=wp.vec3)
        self.saw, self.low = wp.zeros(n, dtype=wp.vec2), wp.array(low, dtype=float)
        self.aim = wp.full(n, height, dtype=float)
        corners, paint = np.zeros((2, n, max(map(len, self.boxes), default=0) + 1, 3), np.float32), exam["shine"]
        for i, boxes in enumerate(self.boxes):
            corners[:, i, : len(boxes)] = boxes[:, :3], boxes[:, 3:]
        if furniture:
            paint = np.tile(np.random.default_rng(seed + 1).uniform(*B["things"], (n // parts, 4 + corners.shape[2])), (parts, 1))
            old = np.arange(4 + corners.shape[2]) < 4 + self.home[:, 4:5]
            paint[old] = np.pad(exam["shine"], ((0, 0), (0, 40)))[:, : paint.shape[1]][old]
        self.homes, self.shine = wp.array(self.home, dtype=float), wp.array(paint, dtype=float)
        self.seen = [wp.array([len(boxes) for boxes in self.boxes], dtype=int), *(wp.array(c, dtype=wp.vec3) for c in corners)]
        self.knob = np.array([share, B["beat"], 0, 0, 0, 0], np.float32)
        self.set(layers=0.5)
        self.knobs, self.power, self.dt = wp.array(self.knob, dtype=float), B["power"], DT / substeps
        zero = np.zeros(n, np.float32)
        self.left, self.right, self.escape, self.side, self.heard, self.quiet, self.flown, self.rested = (zero.copy() for _ in range(8))
        self.on, self.steps, self.toss = np.zeros(n, int), 0, np.ones(n)
        self.rooms, self.been = np.zeros(n, int), 2 ** exam["start"][:, 3].astype(int)
        self.looks = np.zeros((n, 40), np.float32)
        with wp.ScopedCapture() as step:
            for k in range(substeps):
                self.now.clear_forces()
                given = [self.now.body_q, self.now.body_qd, self.flaps, self.wind, self.gust, self.body, self.low, self.aim, self.knobs]
                wp.launch(push, dim=n, inputs=[*given, k * self.dt, flat, self.now.body_f])
                self.pipe.collide(self.now, self.contacts)
                self.solver.step(self.now, self.then, self.control, self.contacts, self.dt)
                self.now, self.then = self.then, self.now
                if flat:
                    wp.launch(hold_level, dim=n, inputs=[self.now.body_q, self.now.body_qd, self.aim])
        high = 1 if flat else high
        self.rays = wp.zeros((n, 27 * high), dtype=wp.vec4)
        with wp.ScopedCapture() as see:
            given = [self.now.body_q, self.homes, self.shine, self.body, self.knobs, high, *self.seen]
            wp.launch(one_ray, dim=self.rays.shape, inputs=[*given, self.rays])
            wp.launch(nose_sees, dim=n, inputs=[self.rays, self.body, self.saw])
        self.step, self.see = step.graph, see.graph
        self.look()
        self.remember(IDLE, self.front, first=True)

    def set(self, trim_g=None, layers=None, down=None, share=None):
        """layers is how many degrees C warmer the air gets for each metre up. Warm air lifts less, so it holds her level."""
        if trim_g is not None:
            self.knob[TRIM] = trim_g * G / 1000
        if layers is not None:
            self.knob[LAYERS] = AIR_KG * G * layers / 295
        if down is not None:
            self.knob[LOOKS_DOWN] = math.radians(down)
        if share is not None:
            self.knob[SHARE] = share

    def look(self):
        wp.capture_launch(self.see)
        metres, wobble = self.saw.numpy().T
        tries = np.maximum(metres + wobble * self.dice.standard_normal((3 - self.steps % 2, self.n)), 0)
        self.front, self.close = tries[-1], tries.min(0)
        self.quiet = np.where((tries != 0).any(0), 0, self.quiet + 1)
        self.front = np.where(self.quiet * DT > B["silent"] - 0.01, 0, self.front)

    def ramp(self, move, seconds):
        ahead = self.power * ((move == FORWARD) * 1.0 - (move == BACK))
        turn = self.power * ((move == RIGHT) * 1.0 - (move == LEFT))
        away = (move != IDLE) & (self.escape > 0)
        slow = ~away & (ahead > 0) & (self.front < B["slow"])
        ahead = np.where(away, -self.power, np.where(slow, ahead * B["slow_share"], ahead))
        turn = np.where(away, B["escape_turn"] * self.side, np.where(slow, turn + B["slow_turn"], turn))
        most = B["ramp"] * seconds
        self.left = self.left + np.clip(np.clip(ahead + turn, -1, 1) - self.left, -most, most)
        self.right = self.right + np.clip(np.clip(ahead - turn, -1, 1) - self.right, -most, most)

    def tired(self):
        """Her chip stops her after 60 s of flying, until she has lain still for rest seconds. 0 turns that off."""
        return (self.rest > 0) & (self.flown * DT > B["tired"] + 0.01)

    def tick(self, move, k, lost):
        """One tenth of a second: the chip decides, she flies, she looks."""
        late = (self.exam["late"] / DT).astype(int)
        wait = self.exam["late"] - late * DT
        quiet = (self.quiet * DT > B["silent"] - 0.01) | self.tired()
        move, self.on = np.where(quiet, IDLE, move), np.where(quiet, IDLE, self.on)
        hears = lambda later: np.where(self.heard + k * DT + later < B["silent"], self.on, IDLE)
        was = np.where(~lost & (k > late), move, hears(0))
        then = np.where(~lost & (k >= late), move, hears(wait))
        backs = ((then != IDLE) | (was != IDLE)) & (self.close < B["stop"]) & (self.escape <= 0)
        self.escape, self.side = np.where(backs, B["escape_steps"], self.escape), np.where(backs, self.toss, self.side)
        self.ramp(was, wait)
        self.ramp(then, DT - wait)
        up = (was != IDLE) | (then != IDLE) | (np.maximum(np.abs(self.left), np.abs(self.right)) >= 0.02)
        self.rested = np.where(up, 0, self.rested + 1)
        self.flown = np.where(self.rested * DT > self.rest + 0.01, 0, self.flown + up)
        self.escape = self.escape - 1
        self.knob[CLOCK] = self.steps * DT
        self.knobs.assign(self.knob)
        self.flaps.assign(np.stack([self.left, self.right], 1).astype(np.float32))
        self.wind.assign(self.breeze())
        self.gust.assign((self.breeze(DT) - self.breeze()) / DT)
        wp.capture_launch(self.step)
        self.steps += 1
        self.look()
        return move

    def breeze(self, later=0.0):
        e, clock = self.exam, self.steps * DT + later
        way = e["wind_from"] + np.copysign(2 * np.pi / e["around"], e["way_round"]) * clock
        way = way + np.sin(2 * np.pi * clock / e["sway_a"] + e["phase_a"]) + np.sin(2 * np.pi * clock / e["sway_b"] + e["phase_b"])
        return (self.air * np.stack([np.cos(way), np.sin(way), 0 * way], 1)).astype(np.float32)

    def remember(self, move, before, first=False):
        shown, old = (np.where(x > B["hears"], 1, x / 4) for x in (self.front, before))
        fresh = np.zeros((self.n, 10), np.float32)
        fresh[:, 0], fresh[:, 1], fresh[:, 9] = shown, 1, shown * 4 < 0.05
        if not first:
            fresh[:, 2] = np.clip((shown - old) * 40, -1, 1)
            fresh[np.arange(self.n), 4 + move] = 1
        self.looks = np.concatenate([self.looks[:, 10:], fresh], 1)

    def one_look(self, move):
        """Three tenths of a second, the time between two of the brain's looks."""
        move, before = np.where(self.tired(), IDLE, move), self.front
        lost, go = self.dice.random(self.n) < self.exam["missed"], move
        for k in range(3):
            go = self.tick(go, k, lost)
        self.on = np.where(lost, self.on, go)
        self.heard = np.where(lost, self.heard + 3 * DT, 3 * DT - self.exam["late"])
        self.remember(move, before)
        self.count()

    def fly(self, move):
        """One move is 4 looks, 1.2 seconds."""
        for _ in range(4):
            self.one_look(move)
        self.toss = np.where(self.dice.random(self.n) < 0.5, -1, 1)

    def places(self):
        return self.now.body_q.numpy()

    def count(self):
        x, y = self.places()[:, :2].T
        gap = lambda b: np.hypot(x - np.clip(x, b[:, 0], b[:, 2]), y - np.clip(y, b[:, 1], b[:, 3]))
        room = np.full(self.n, -1)
        for k in range(4, -1, -1):
            inside = (self.home[:, 147 + k] >= 0) & (gap(self.home[:, 127 + 4 * k : 131 + 4 * k]) == 0)
            room = np.where(inside, self.home[:, 147 + k], room)
        for k in range(3):
            door = self.home[:, 152 + 4 * k : 156 + 4 * k]
            room = np.where((door[:, 2] > 0) & (gap(door) < R - 0.001), -1, room)
        room = room.astype(int)
        new = (room >= 0) & ((self.been >> np.maximum(room, 0)) & 1 == 0)
        self.been, self.rooms = np.where(new, self.been + (1 << np.maximum(room, 0)), self.been), self.rooms + new
