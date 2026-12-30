"""Belfy lying down like a seal, drawn at the sizes in shape.json. Only a drawing: she still flies like the round body."""

import json

import numpy as np

from belfy3d import HALF, HERE, R
from scene import (
    balloon,
    battery,
    booster,
    box,
    chip,
    droop,
    flipper,
    motor,
    nose,
    rod,
    sheet,
    todays,
)

FINGERS = ((0.95, -0.55), (0.92, -0.05), (0.84, 0.35), (0.72, 0.66), (0.56, 0.9))
PRINT, SLIDE = np.array((2045, 824)) / 1200, np.array((0, 0.082))


def fat(u):
    """How much thicker or thinner than a plain egg she is along her length: round head, small neck, thin tail. Same foil inside, same middle."""
    return np.sqrt(1 + 0.21 * (7 * u**3 - 3 * u) + 0.1 * (5 * u**2 - 1))


def long_balloon(s):
    """Today's foil, pleats and rim, pulled out to the seal's length. The face is laid around the nose, halfway between straight on and wrapped, and higher so the rim and her sensor sit under her smile."""
    half, (points, _, tris, _) = np.array(s["balloon_half_sizes"][0]), balloon()
    points = points / (R, R, HALF)
    size = np.linalg.norm(points, axis=1, keepdims=True)
    way = points / size
    slim = fat(way[:, :1])
    out = np.stack([way[:, 0] / half[0], way[:, 1] / half[1], 0 * size[:, 0]], 1)
    skin = way * half * np.hstack([1 + 0 * slim, slim, slim]) - (1 - size) * R * np.linalg.norm(way[:, :2], axis=1, keepdims=True) * out / np.maximum(np.linalg.norm(out, axis=1, keepdims=True), 1e-9)
    grids = np.split(skin, [len(skin) - 4 * 865])
    parts = [sheet(grid.reshape(-1, 865, 3)) for grid in grids]
    u = np.linspace(1, -1, 4001)
    round_ = half[1] * np.sqrt(1 - u**2) * fat(u)
    walked = np.concatenate([[0], np.hypot(np.diff(u * half[0]), np.diff(round_)).cumsum()])
    far = (np.interp(-way[:, 0], -u, walked) + np.interp(-way[:, 0], -u, round_)) / 2
    flat = far[:, None] * way[:, 1:] / np.maximum(np.linalg.norm(way[:, 1:], axis=1, keepdims=True), 1e-9) - SLIDE
    uvs = (0.5 + flat / PRINT).clip(0.01, 0.99)
    uvs[len(grids[0]) :] = 0.02
    return np.concatenate([p[0] for p in parts]), np.concatenate([p[1] for p in parts]), tris, uvs


def skin(s, x, angle, off=0.0):
    """A spot on her foil at x, this many radians below her side. Between two balloons it's the straight line from belly to belly."""
    middle, half = np.array(s["balloon_middles"][0]), np.array(s["balloon_half_sizes"][0])
    u = max(abs(x) - middle[0], 0) / half[0] * np.sign(x)
    ring = half[1:] * np.sqrt(max(1 - u**2, 1e-12)) * (fat(u) if middle[0] == 0 else 1)
    way = np.array((np.cos(angle), -np.sin(angle)))
    return x, *(way * (1 / np.linalg.norm(way / ring) + off))


def turned(mesh, axes):
    return mesh[0] @ axes.T, mesh[1] @ axes.T, *mesh[2:]


def moved(parts, at):
    points = np.concatenate([mesh[0] for _, mesh in parts])
    by = np.array(at) - (points.min(0) + points.max(0)) / 2
    return [(look, (mesh[0] + by, *mesh[1:])) for look, mesh in parts]


def axes(blade, chord):
    """The flipper's own axes: through the film, across it, and back up to the motor."""
    return np.stack([np.cross(chord, -blade), chord, -blade], 1)


def tail(s):
    """Two hind flippers pressed together, standing up."""
    start, long, tall = s["tail_fan"]
    film = []
    for up in (1, -1):
        blade, chord = np.array((-np.cos(0.55), 0, up * np.sin(0.55))), np.array((np.sin(0.55), 0, up * np.cos(0.55)))
        film += [(look, turned((mesh[0] * (1, 0.6, 1), *mesh[1:]), axes(blade, chord))) for look, mesh in flipper(1, 0.0015, 0.06, FINGERS)]
    points = np.concatenate([mesh[0] for look, mesh in film if look == "fin"])
    low, high = points.min(0), points.max(0)
    scale = np.array((long, 1, tall)) / (high[0] - low[0], 1, high[2] - low[2])
    return [(look, ((mesh[0] - (high[0], 0, 0)) * scale + (start, 0, 0), *mesh[1:])) for look, mesh in film]


def lying(role):
    s = {k: row["value"] for k, row in json.loads((HERE / "shape.json").read_text(encoding="utf-8"))[role].items()}
    at = {name: np.array(spot) for name, _, *spot in s["parts"]}
    brain, power, boost, glass = at["chip and buzzer"], at["battery"], at["booster, switch, cards"], s["nose_sensor"][2]
    ahead = max(np.linspace(0.4, 0.7, 3001), key=lambda x: (skin(s, x, np.pi / 2)[2] <= glass) * x)
    top = brain[2] + 0.006
    ends = min(power[0], boost[0]) - 0.03, max(power[0], brain[0]) + 0.035
    out = {}
    if len(s["balloon_middles"]) == 1:
        out["balloon"] = (0, 0, 0), [("face", long_balloon(s))], None
    else:
        points, normals, tris, uvs = balloon()
        out["balloon front"] = s["balloon_middles"][0], [("face", (points, normals, tris, (uvs - SLIDE / PRINT).clip(0.01, 0.99)))], None
        out["balloon back"] = s["balloon_middles"][1], [("foil", (points, normals, tris))], None
    parts = [
        *tail(s), *nose(ahead + 0.005, glass), *moved(chip(0), brain), *moved(battery(0), power), *moved(booster(0), boost),
        box("paper", *ends, -0.02, 0.02, top, top + 0.003, 0.001),
        *(box("paper", x - 0.012, x + 0.012, -0.012, 0.012, top, skin(s, x, np.pi / 2)[2] + 0.006) for x in ends),
    ]
    run = ahead - (ahead - brain[0] - 0.02) * np.linspace(1, 0, 60) ** 3
    for k, look in enumerate(("red", "dark", "yellow", "servo")):
        parts.append(rod(look, 0.0008, *(skin(s, x, np.pi / 2 + 0.012 * (k - 1.5), 0.002) for x in run)))
    if "height sensor" in at:
        x, _, z = at["height sensor"]
        parts += [box("red", x - 0.0127, x + 0.0127, -0.0127, 0.0127, z, z + 0.0016, 0.0002), box("dark", x - 0.0025, x + 0.0025, -0.0015, 0.0015, z - 0.0024, z, 0.0002)]
    if "spine" in s:
        x, y, z, long, thick = s["spine"]
        parts.append(rod("dark", thick / 2, (x - long / 2, y, z), (x + long / 2, y, z)))
    if "wheel" in s:
        x, low = s["wheel"][2], -1.4
        parts += [rod("dark", 0.001, (x, 0, s["spine"][2]), (x, 0, low + 0.02)), rod("paper", 0.02, (x, -0.0006, low + 0.02), (x, 0.0006, low + 0.02))]
    fins = {}
    for job in ("row", "lift")[: 1 + ("lift_hinge" in s)]:
        for side, way in (("left", 1), ("right", -1)):
            hinge, blade, shaft = (np.array(s[f"{job}_{k}"], float) for k in ("hinge", "blade", "shaft"))
            hinge, blade, shaft = hinge * (1, way, 1), blade * (1, way, 1) / np.linalg.norm(blade), shaft * (way, 1, way) / np.linalg.norm(shaft)
            chord = np.array((-1.0, 0, 0)) if job == "lift" else shaft * way
            frame = axes(blade, chord)
            fins[f"{side} {job}"] = tuple(hinge), [(look, turned(mesh, frame)) for look, mesh in flipper(1, 0.0015, 0.05, FINGERS)], tuple(shaft)
            look, mesh = motor(0, 1, 0)
            points, normals, tris = turned(mesh, frame)
            parts.append((look, (points + hinge, normals, tris)))
            if "spine" in s:
                parts.append(rod("paper", 0.0014, s["spine"][:3], hinge))
                path = droop((boost[0], way * 0.015, top), hinge, 0.01)
            else:
                angle = np.arctan2(-hinge[2], hinge[1])
                parts += [rod("paper", 0.0014, hinge, skin(s, hinge[0] + x, angle, -0.004)) for x in (-0.03, 0.03)]
                path = np.array([skin(s, brain[0] + (hinge[0] - brain[0]) * t, np.pi / 2 + (angle - np.pi / 2) * t, 0.002) for t in np.linspace(0, 1, 24)])
            parts += [rod(look, 0.0008, *(path + (0.002 * k, 0, 0))) for k, look in enumerate(("yellow", "red", "dark"))]
    return out | {"body": ((0, 0, 0), parts, None)} | fins


BODIES = {"today": todays, "main": lambda: lying("main"), "spare": lambda: lying("spare")}
