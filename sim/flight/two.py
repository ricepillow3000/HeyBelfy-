"""Three ways to make her two round balloons look like a seal. Only drawings: nobody has built or flown them."""

import numpy as np

import scene
from belfy3d import HUB, LONG, R
from scene import (
    LOOKS,
    balloon,
    battery,
    booster,
    box,
    chip,
    droop,
    face,
    flipper,
    motor,
    nose,
    rod,
)
from seal import BODIES, FINGERS, SLIDE, axes, moved, turned

IDEAS = {
    "sleek": {
        "front": (0.262, 0, 0),
        "back": (-0.262, 0, 0),
        "battery": -0.29,
        "nape": (0.07, -0.07, 1.5),
        "rump": None,
        "hinge": (0.10, 0.165, -0.12),
        "droop": 60,
        "back_by": 20,
        "hind": (0.14, 0.125, 30),
        "sensor": -0.03,
        "whisker": (0.10, -0.02),
        "spots": 40,
    },
    "head_up": {
        "front": (0.248, 0.06, 4),
        "back": (-0.248, -0.06, 6),
        "nape": None,
        "rump": (0.93, 0.12, 0.02),
        "hinge": (0.12, 0.165, -0.065),
        "droop": 60,
        "back_by": 20,
        "hind": (0.13, 0.145, 30),
        "battery": -0.265,
        "sensor": 0.03,
        "whisker": (0.10, 0.045),
        "spots": 40,
    },
    "pup": {
        "front": (0.215, 0.03, 105),
        "back": (-0.215, -0.03, 0),
        "battery": -0.18,
        "nape": None,
        "rump": (0.9, 0.10, 0.02),
        "hinge": (0.08, 0.17, -0.13),
        "droop": 60,
        "back_by": 20,
        "hind": (0.15, 0.13, 30),
        "sensor": -0.155,
        "whisker": (0.08, -0.015),
        "spots": 40,
    },
}
INK = np.array((92, 98, 124))


def nose_up(degrees):
    c, s = np.cos(np.radians(degrees)), np.sin(np.radians(degrees))
    return np.array(((c, 0, -s), (0, 1, 0), (s, 0, c)))


def placed(where):
    points, normals, tris, uvs = balloon()
    if where[2] > 45:
        uvs = (
            0.5
            + points[:, 1::-1] / 0.56 * (0.5, 1)
            + np.where(points[:, 2:] < 0, (-0.25, 0), (0.25, 0))
        )
        uvs[-4 * 865 :] = 0.005
    turn = nose_up(where[2])
    return points @ turn.T + (where[0], 0, where[1]), normals @ turn.T, tris, uvs


def film(grid):
    """An open piece of thin film over a grid of points, drawn on both sides."""
    m, n = grid.shape[:2]
    way = np.cross(np.gradient(grid, axis=1), np.gradient(grid, axis=0)).reshape(-1, 3)
    way /= np.maximum(np.linalg.norm(way, axis=1, keepdims=True), 1e-12)
    a = (np.arange(m - 1)[:, None] * n + np.arange(n - 1)).ravel()
    tris = np.concatenate(
        [np.stack([a, a + 1, a + n + 1], 1), np.stack([a, a + n + 1, a + n], 1)]
    )
    points = grid.reshape(-1, 3)
    return (
        np.concatenate([points, points]),
        np.concatenate([way, -way]),
        np.concatenate([tris, tris[:, ::-1] + m * n]),
    )


def hoop(where, x, turn):
    """The balloon's own outline where a flat plane cuts it at x, a hair outside the foil."""
    size, start = (
        np.diag((1 / R, 1 / R, 1 / scene.HALF)) @ nose_up(where[2]).T,
        np.array((x - where[0], 0, 0)),
    )
    lows = np.linspace(-R, R, 4001)
    inside = (
        np.linalg.norm((start[:, None] + np.outer((0, 0, 1), lows)).T @ size.T, axis=1)
        < 1
    )
    start[2] = lows[inside].mean()
    way = np.stack([0 * turn, np.sin(turn), np.cos(turn)], 1) @ size.T
    begin = size @ start
    a, b, c = (way**2).sum(1), way @ begin, begin @ begin - 1
    out = 1.01 * (np.sqrt(b**2 - a * c) - b) / a
    return np.stack(
        [0 * turn + x, out * np.sin(turn), where[1] + start[2] + out * np.cos(turn)], 1
    )


def nape(name, s):
    """Film over the top and sides of the waist, pulled straight from balloon to balloon, with spots."""
    ahead, behind, around = s["nape"]
    turn, dice = np.linspace(-around, around, 200), np.random.default_rng(5)
    one, two, t = (
        hoop(s["front"], ahead, turn),
        hoop(s["back"], behind, turn),
        np.linspace(0, 1, 100)[:, None, None],
    )
    grid = one + (two - one) * t
    kept = []
    for spot in grid.reshape(-1, 3)[dice.integers(0, grid.size // 3, 900)]:
        if all(np.linalg.norm(spot - k) > 0.05 for k in kept):
            kept.append(spot)
    paint(
        f"{name} nape",
        np.full((*grid.shape[:2], 3), 255.0),
        grid,
        kept[:14],
        0 * grid[..., 0],
        dice,
    )
    points, normals, tris = film(grid)
    uvs = np.stack(
        np.meshgrid(np.linspace(0, 1, 200), np.linspace(1, 0, 100)), -1
    ).reshape(-1, 2)
    return points, normals, tris, np.concatenate([uvs, uvs])


def rump(s):
    """A film cone that carries the back balloon on into a thin tail."""
    start, past, thin = s["rump"]
    x, z, tip = s["back"]
    turn, t = np.linspace(0, 2 * np.pi, 97), np.linspace(0, 1, 30)[:, None]
    ring = np.sqrt(1 - start**2)
    side, high = (
        (ring * 1.01 * k) * (1 - t) ** 1.35 + thin * (1 - (1 - t) ** 1.35)
        for k in (R, scene.HALF)
    )
    grid = np.stack(
        [
            -start * R - ((1 - start) * R + past) * t + 0 * turn,
            side * np.sin(turn),
            high * np.cos(turn),
        ],
        -1,
    )
    return film(grid @ nose_up(tip).T + (x, 0, z))


def skins(name, s):
    """Her own face, untouched, with marker spots around it."""
    dice, plain = np.random.default_rng(12), face().astype(float)
    high, wide = plain.shape[:2]
    points, _, _, uvs = balloon()
    line, up = (x[: 129 * 865].reshape(129, 865, -1)[:, 432] for x in (points, uvs))
    v = 1 - (np.arange(high) + 0.5) / high
    out, tall = (
        np.interp(v, up[:, 1], np.hypot(line[:, 0], line[:, 1])),
        np.interp(v, up[:, 1], line[:, 2]),
    )
    turn = ((np.arange(wide) + 0.5) / wide - 0.5) * 2 * np.pi
    around = np.stack(
        [
            out[:, None] * np.cos(turn),
            out[:, None] * np.sin(turn),
            np.broadcast_to(tall[:, None], (high, wide)),
        ],
        -1,
    )
    for part in ("front", "back"):
        x, z, tip = s[part]
        flat, picture, shy = around, np.full_like(plain, 255), np.zeros((high, wide))
        if part == "front" and tip > 45:
            down, across = np.mgrid[:1200, :2400] / 1200 + 1 / 2400
            y, low = (across % 1 - 0.5) * 0.56, (0.5 - down) * 0.56
            dome = scene.HALF * np.sqrt(np.clip(1 - (y**2 + low**2) / R**2, 0, 1))
            flat, picture = (
                np.stack([low, y, np.where(across < 1, -dome, dome)], -1),
                np.full((1200, 2400, 3), 255.0),
            )
            u, w = high / 2 - (low - 0.01) * 1200, wide / 2 + y * 1200
            on = (across < 1) & (abs(low) < 0.25)
            picture[on] = plain[u[on].astype(int).clip(0, high - 1), w[on].astype(int)]
            shy = (across < 1) * (np.hypot(y / 0.23, low / 0.17) < 1)
        elif part == "front":
            picture, shy = (
                np.roll(plain, -round(SLIDE[1] * 1200), 0),
                np.tile(abs(turn) < 1.05, (high, 1)),
            )
        at = flat @ nose_up(tip).T + (x, 0, z)
        kept, rows, columns = [], *shy.shape
        for spot in at[dice.integers(0, rows, 5000), dice.integers(0, columns, 5000)]:
            if spot[2] - z > -0.01 and all(
                np.linalg.norm(spot - k) > 0.05 for k in kept
            ):
                kept.append(spot)
        paint(f"{name} {part}", picture, at, kept[: s["spots"]], shy, dice)


def paint(look, picture, at, spots, shy, dice):
    ink = np.zeros(at.shape[:2], np.float32)
    for spot in spots:
        big = dice.uniform(0.004, 0.015)
        for _ in range(3):
            near = np.linalg.norm(at - spot - dice.normal(0, 0.5 * big, 3), axis=2)
            ink = np.maximum(ink, np.clip((big - near) / 0.003, 0, 1))
    ink = (ink * (1 - shy))[..., None] * 0.8
    scene.PRINTS[look], LOOKS[look] = (
        (picture * (1 - ink) + INK * ink).clip(0, 255).astype(np.uint8),
        ((0.93, 0.93, 0.96), 0.36, 0.52, look),
    )


def whiskers(s, head):
    out, (y, z) = [], s["whisker"]
    for way in (1, -1):
        for k in (-1, 0, 1):
            spot = np.array((0, way * (y + 0.008 * abs(k)), z + 0.013 * k))
            close = head[np.hypot(*(head[:, 1:] - spot[1:]).T) < 0.008]
            root, t = close[close[:, 0].argmax()], np.linspace(0, 1, 12)[:, None]
            out.append(
                rod(
                    "slate",
                    0.0011,
                    *(
                        root
                        + 0.13 * t * (0.45, way * 0.9, 0.16 * k)
                        - 0.03 * t**2 * (0.5, 0, 1)
                    ),
                )
            )
    return out


def hind(s, end):
    """Two hind flippers trailing close together, each leaning out from the other so they show from the side and from above."""
    long, wide, lean = s["hind"]
    out = []
    for way in (1, -1):
        a = np.radians(lean)
        blade, chord = (
            np.array((-0.985, way * 0.12, 0.12)),
            np.array((0, way * np.sin(a), np.cos(a))),
        )
        chord -= blade * (chord @ blade) / (blade @ blade)
        frame = axes(blade / np.linalg.norm(blade), chord / np.linalg.norm(chord))
        for look, mesh in flipper(1, 0.0015, 0.03, FINGERS):
            points = (mesh[0] + (0, 0, HUB)) * (1, wide / 0.15, long / LONG)
            out.append((look, turned((points + (0, 0.35 * wide, 0), *mesh[1:]), frame)))
    return [(look, (mesh[0] + end, *mesh[1:])) for look, mesh in out]


def under(points, x):
    near = points[(abs(points[:, 0] - x) < 0.02) & (abs(points[:, 1]) < 0.02)]
    return near[:, 2].min()


def drawn(name):
    s = IDEAS[name]
    skins(name, s)
    head, tail_ = placed(s["front"]), placed(s["back"])
    both = np.concatenate([head[0], tail_[0]])
    floor = both[:, 2].min() - 0.015
    power = s["battery"]
    ahead = head[0][
        (abs(head[0][:, 2] - s["sensor"]) < 0.012) & (abs(head[0][:, 1]) < 0.02), 0
    ].max()
    end = tail_[0][tail_[0][:, 0].argmin()] * (1, 0, 1)
    parts = []
    if s["rump"]:
        parts.append(("foil", rump(s)))
        end = parts[-1][1][0][29 * 97 : 30 * 97].mean(0) + (0.02, 0, 0)
    if s["nape"]:
        parts.append((f"{name} nape", nape(name, s)))
    ends = 0.0, 0.14
    top = floor + 0.006
    parts += [
        *hind(s, end),
        *whiskers(s, head[0]),
        *nose(ahead + 0.005, s["sensor"]),
        *moved(chip(0), (0.10, 0, floor)),
        *moved(battery(0), (power, 0, under(both, power) - 0.004)),
        *moved(booster(0), (0.05, 0, floor)),
        box("paper", *ends, -0.02, 0.02, top, top + 0.003, 0.001),
        *(
            box(
                "paper",
                x - 0.012,
                x + 0.012,
                -0.012,
                0.012,
                top,
                under(both, x) + 0.006,
            )
            for x in ends
        ),
        rod(
            "dark",
            0.001,
            (s["back"][0], 0, s["back"][1]),
            (0, 0, 0),
            (s["front"][0], 0, s["front"][1]),
        ),
        rod("dark", 0.001, (0, 0, top), (0, 0, -1.38)),
        rod("paper", 0.02, (0, -0.0006, -1.38), (0, 0.0006, -1.38)),
    ]
    run = np.linspace(0.12, ahead, 40)
    chin = [min(under(both, x) - 0.002, s["sensor"]) for x in run]
    parts += [
        rod(look, 0.0008, *np.stack([run, 0 * run + 0.002 * (k - 1.5), chin], 1))
        for k, look in enumerate(("red", "dark", "yellow", "servo"))
    ]
    run = np.linspace(power + 0.02, 0.05, 40)
    parts += [
        rod(look, 0.0008, *((x, y, max(under(both, x) - 0.002, floor)) for x in run))
        for y, look in ((0.002, "red"), (-0.002, "dark"))
    ]
    fins, d, back = {}, np.radians(s["droop"]), np.radians(s["back_by"])
    for side, way in (("left", 1), ("right", -1)):
        hinge, shaft = (
            np.array(s["hinge"]) * (1, way, 1),
            np.array((0, np.sin(d) * way, np.cos(d))) * way,
        )
        out = np.array((0, way * np.cos(d), -np.sin(d)))
        blade = np.cos(back) * out - np.sin(back) * np.array((1, 0, 0))
        frame = axes(blade, shaft * way)
        fins[f"{side} row"] = (
            tuple(hinge),
            [
                (look, turned(mesh, frame))
                for look, mesh in flipper(1, 0.0015, 0.05, FINGERS)
            ],
            tuple(shaft),
        )
        look, mesh = motor(0, 1, 0)
        points, normals, tris = turned(mesh, axes(out, shaft * way))
        parts += [
            (look, (points + hinge, normals, tris)),
            rod("paper", 0.0014, (0, 0, -0.01), hinge),
        ]
        path = droop((0.05, way * 0.015, top), hinge, 0.01)
        parts += [
            rod(look, 0.0008, *(path + (0.002 * k, 0, 0)))
            for k, look in enumerate(("yellow", "red", "dark"))
        ]
    return {
        "balloon front": ((0, 0, 0), [(f"{name} front", head)], None),
        "balloon back": ((0, 0, 0), [(f"{name} back", tail_)], None),
        "body": ((0, 0, 0), parts, None),
    } | fins


BODIES |= {name: (lambda name=name: drawn(name)) for name in IDEAS}
