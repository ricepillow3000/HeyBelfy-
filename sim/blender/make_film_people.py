"""Builds the two adults for the Blender film and exports them to sim/godot/models/film.

person_a.glb and person_b.glb stand and can walk (they have bones), person_a_sit.glb and person_b_sit.glb sit.
All four carry the faces happy, sad, calm and surprised as shape keys, and nobody real was copied.
film_people.py loads and moves them. The low-poly people Godot uses come from make_person.py and stay as they are.
Run: blender -b --factory-startup --python-exit-code 1 --python sim/blender/make_film_people.py -- [--only a|b] [--sheet FILE.png] [--no-models]
They face -Y in Blender. Feet are on the floor at the origin. Sitting, their bottom rests at 0.45 m.
"""
import argparse
import ast
import math
import pathlib
import re
import sys

import bpy
import numpy as np
import openvdb
from mathutils import Matrix, Vector

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import film_people

HEAD = np.array([0.0, 0.004, 1.588])
LOOKS = {
    "a": {"skin": (0.58, 0.32, 0.20), "blush": (0.62, 0.22, 0.14), "lips": (0.36, 0.11, 0.08), "hair": (0.030, 0.016, 0.010), "beard": 0.22,
          "top": (0.62, 0.30, 0.045), "under": (0.80, 0.79, 0.76), "pants": (0.035, 0.065, 0.16), "shoes": (0.78, 0.77, 0.74), "iris": (0.12, 0.05, 0.02),
          "long": False, "jaw": 1.06, "nose": 1.0, "lash": 0.8, "brow": 3.6, "shoulder": 0.172, "hand": 1.0,
          "torso": [(0.80, 0.178, 0.128, 0.016), (0.93, 0.177, 0.128, 0.013), (1.06, 0.160, 0.115, 0.002), (1.18, 0.167, 0.118, -0.004),
                    (1.28, 0.172, 0.118, -0.002), (1.36, 0.150, 0.098, 0.008), (1.42, 0.106, 0.085, 0.009), (1.47, 0.072, 0.072, 0.010)],
          "hips": (0.154, 0.108), "thigh": (0.080, 0.065, 0.057)},
    "b": {"skin": (0.73, 0.42, 0.29), "blush": (0.76, 0.27, 0.20), "lips": (0.56, 0.16, 0.14), "hair": (0.32, 0.155, 0.05), "beard": 0.0,
          "top": (0.045, 0.24, 0.21), "under": (0.82, 0.80, 0.75), "pants": (0.30, 0.235, 0.16), "shoes": (0.20, 0.035, 0.03), "iris": (0.06, 0.16, 0.15),
          "long": True, "jaw": 0.93, "nose": 0.86, "lash": 1.25, "brow": 2.4, "shoulder": 0.156, "hand": 0.9,
          "torso": [(0.80, 0.180, 0.128, 0.016), (0.93, 0.174, 0.126, 0.014), (1.06, 0.136, 0.101, 0.003), (1.16, 0.142, 0.110, -0.006),
                    (1.25, 0.149, 0.119, -0.011), (1.35, 0.132, 0.092, 0.008), (1.42, 0.097, 0.081, 0.009), (1.47, 0.070, 0.071, 0.010)],
          "hips": (0.156, 0.108), "thigh": (0.080, 0.060, 0.050)},
}
POSES = {
    "stand": {"hip": (0.088, 0.004, 0.905), "knee": (0.096, -0.012, 0.50), "ankle": (0.100, 0.036, 0.088), "elbow": (0.234, 0.022, 1.125), "wrist": (0.262, -0.012, 0.885),
              "point": (0.10, -0.12, -1.0), "palm": (-1.0, -0.15, -0.1), "root": (0, 0, 0), "lean": 0.0},
    "sit": {"hip": (0.088, 0.105, 0.545), "knee": (0.112, -0.340, 0.545), "ankle": (0.108, -0.392, 0.088), "elbow": (0.232, 0.075, 0.775), "wrist": (0.142, -0.150, 0.665),
            "point": (-0.12, -1.0, -0.22), "palm": (-0.15, 0.1, -1.0), "root": (0, 0.115, -0.36), "lean": -4.0},
}
EYE = np.array([31.0, -70.0, 7.0])
LID_UP, LID_LOW, BROW = 6.2, 4.8, 25.5
OPEN = {"happy": (1.5, 7.5), "surprised": (4.0, 10.0)}
CLOSE = {"happy": (0.06, 0.40), "sad": (0.40, 0.0), "calm": (0.50, 0.06), "surprised": (-0.36, -0.10)}


def ball(p, c, r):
    return np.linalg.norm(p - np.float32(c), axis=-1) - r


def egg(p, c, r):
    q = (p - np.float32(c)) / np.float32(r)
    k = np.linalg.norm(q, axis=-1)
    return k * (k - 1) / (np.linalg.norm(q / np.float32(r), axis=-1) + 1e-6)


def rod(p, a, b, ra, rb):
    a, b = np.float32(a), np.float32(b)
    h = np.clip((p - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1)
    return np.linalg.norm(p - a - h[..., None] * (b - a), axis=-1) - (ra + (rb - ra) * h)


def slab(p, c, half, r):
    q = np.abs(p - np.float32(c)) - np.float32(half) + r
    return np.linalg.norm(np.maximum(q, 0), axis=-1) + np.minimum(q.max(-1), 0) - r


def melt(a, b, k):
    h = np.maximum(k - np.abs(a - b), 0) / k
    return np.minimum(a, b) - h * h * k / 4


def carve(a, b, k):
    return -melt(-a, b, k)


def ease(x, lo, hi):
    t = np.clip((x - lo) / (hi - lo), 0, 1)
    return t * t * (3 - 2 * t)


def mirror(p):
    return np.concatenate([np.abs(p[..., :1]), p[..., 1:]], -1)


def ripple(p, waves, seed):
    rng = np.random.default_rng(seed)
    out = np.zeros(p.shape[:-1], np.float32)
    for size, lean in waves:
        for _ in range(4):
            way = rng.normal(size=3) * lean
            out += np.sin(p @ np.float32(way / np.linalg.norm(way) * 2 * math.pi / size) + rng.uniform(0, 6.3)).astype(np.float32)
    return out / (4 * len(waves))


def solid(name, field, lo, hi, step, mat, faces):
    lo, hi = np.float32(lo), np.float32(hi)
    axes = [np.arange(a, b + step, step, dtype=np.float32) for a, b in zip(lo, hi)]
    slabs = [field(np.stack(np.meshgrid(axes[0][i:i + 24], axes[1], axes[2], indexing="ij"), -1)) for i in range(0, len(axes[0]), 24)]
    grid = openvdb.FloatGrid(4 * step)
    grid.copyFromArray(np.clip(np.concatenate(slabs), -4 * step, 4 * step).astype(np.float32))
    points, quads = grid.convertToQuads()
    return raw(name, points * step + lo, quads[:, ::-1], mat, faces)


def raw(name, points, quads, mat, faces=None):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(np.asarray(points, float).tolist(), [], [[int(i) for i in q] for q in quads])
    mesh.materials.append(mat)
    mesh.shade_smooth()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    if faces and len(quads) * 2 > faces:
        thin = obj.modifiers.new("Thin", "DECIMATE")
        thin.ratio = faces / (len(quads) * 2)
        with bpy.context.temp_override(object=obj, active_object=obj, selected_objects=[obj]):
            bpy.ops.object.modifier_apply(modifier="Thin")
        obj.data.shade_smooth()
    return obj


def tube(name, points, radii, mat, sides=8):
    points, rings = np.asarray(points, float), []
    along = np.gradient(points, axis=0)
    for at, way, r in zip(points, along / np.linalg.norm(along, axis=1)[:, None], radii):
        side = np.cross(way, (0, 1, 0))
        side /= np.linalg.norm(side)
        up = np.cross(side, way)
        turn = np.linspace(0, 2 * math.pi, sides, endpoint=False)
        rings.append(at + r * (np.cos(turn)[:, None] * side + np.sin(turn)[:, None] * up))
    n = len(points)
    quads = [(i * sides + j, i * sides + (j + 1) % sides, (i + 1) * sides + (j + 1) % sides, (i + 1) * sides + j) for i in range(n - 1) for j in range(sides)]
    caps = [tuple(range(sides))[::-1], tuple(range((n - 1) * sides, n * sides))]
    return raw(name, np.concatenate(rings), quads + caps, mat)


def paint(name, color, rough, **extra):
    mat = bpy.data.materials.new(name)
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*color, 1)
    bsdf.inputs["Roughness"].default_value = rough
    for key, value in extra.items():
        bsdf.inputs[key.replace("_", " ")].default_value = value
    return mat


def head_field(l):
    def field(p):
        q = mirror(p)
        d = egg(p, (0, 16, 22), (73, 92, 88))
        d = melt(d, rod(p, (0, -19, -8), (0, -35, -66), 61, 41 * l["jaw"]), 30)
        d = melt(d, rod(q, (45 * l["jaw"], 2, -44), (15 * l["jaw"], -50, -86), 13, 15), 34)
        d = melt(d, ball(p, (0, -60, -88), 15 * l["jaw"]), 20)
        d = melt(d, ball(q, (33, -50, -22), 22), 30)
        d = melt(d, ball(q, (27, -46, -52), 25), 24)
        d = melt(d, rod(q, (10, -75, 27), (40, -62, 28), 9, 7), 18)
        d = melt(d, rod(p, (0, 20, -60), (0, 26, -185), 44 * l["jaw"], 51 * l["jaw"]), 20)
        d = carve(d, egg(q, EYE + (0, -24, 0), (20, 17, 13)), 12)
        n = l["nose"]
        d = melt(d, rod(p, (0, -78, 12), (0, -78 - 21 * n, -20), 6, 8.2 * n), 10)
        d = melt(d, ball(p, (0, -80 - 21 * n, -22), 8.6 * n), 5)
        d = melt(d, ball(q, (10 * n, -88, -25), 6.6 * n), 6)
        d = carve(d, egg(q, (6 * n, -93, -34), (3.6, 5, 4)), 3)
        d = melt(d, rod(q, (0, -78.5, -51), (21, -68, -56.5), 5.2, 2.2), 5)
        d = melt(d, rod(q, (0, -77, -62), (17, -69, -60.4), 6.4, 3.0), 5)
        d = carve(d, rod(q, (0, -86.5, -56.2), (25, -72, -58.4), 1.5, 0.9), 2.5)
        lid = ball(q, EYE, 15.2)
        d = melt(d, lid, 7)
        u = (q[..., 0] - EYE[0]) / 14.5
        arch = np.maximum(1 - u * u, -2)
        gap = np.maximum(q[..., 2] - (EYE[2] + 1.4 * u + LID_UP * arch), EYE[2] + 1.4 * u - LID_LOW * arch - q[..., 2])
        d = carve(d, np.maximum(gap, q[..., 1] - (EYE[1] + 2)), 1.6)
        lean = np.stack([q[..., 0], q[..., 1] - 0.18 * (q[..., 2] + 4), q[..., 2]], -1)
        ear = carve(egg(lean, (75, 14, -3), (8, 17, 29)), egg(lean, (84, 10, 0), (7, 10, 19)), 5)
        return melt(d, ear, 5)
    return field


def hairline(y):
    return np.interp(y, [-110, -82, -60, -40, -24, -14, 4, 30, 44, 110], [60, 60, 56, 40, 14, -26, -14, -30, -62, -70])


def short_hair(p):
    round_ = np.arctan2(p[..., 0], p[..., 2] + 10)
    edge = hairline(p[..., 1]) + 1.5 * np.sin(p[..., 0] * 0.4) - p[..., 2]
    thick = ease(-edge, -2, 30)
    d = egg(p, (0, 18, 27), (77, 95, 89))
    q = mirror(p)
    for x, z, r in ((6, 96, 13), (24, 93, 13), (41, 84, 11)):
        d = melt(d, rod(q, (x, -58, z), (x * 1.05, 10, z + 9), r, r + 4), 16)
    d -= 4.5 * thick
    d += thick * (1.3 * np.sin(round_ * 52 + 2.0 * np.sin(p[..., 1] * 0.05) + 1.6 * np.sin(p[..., 2] * 0.08)) + 2.0 * ripple(p, [(34, (1, 0.35, 1))], 3))
    return -melt(-d, -edge * 0.6, 6)


def long_hair(p):
    x, y, z = p[..., 0], p[..., 1], p[..., 2]
    part = 20.0
    d = egg(p, (0, 18, 28), (84, 101, 93))
    d = melt(d, egg(p, (0, 22, -45), (91, 86, 118)), 26)
    off = np.abs(x - part)
    around = np.arctan2(x, -(y - 16))
    back = ease(y, 35, 80)
    wave = 2.0 * np.sin(z * 0.045 + 0.02 * x) + 1.2 * np.sin(z * 0.09 + 1)
    d += (1 - back) * 1.3 * np.sin(y * 0.72 - off * 0.52 + wave) + back * 1.3 * np.sin(around * 50 + wave)
    d += 2.4 * ripple(p, [(60, (1, 1, 0.2))], 5)
    d += 3.5 * np.exp(-((off / 3.5) ** 2)) * ease(z, 70, 95) * ease(y, 55, 30)
    wide = np.interp(z, [-160, -120, -70, -10, 30, 70], [46, 52, 59, 62, 60, 60])
    window = np.maximum(z - (66 - 0.0085 * (x - part) ** 2), np.abs(x) - wide)
    window = np.maximum(window * 0.85, y - 2)
    d = carve(d, window, 9)
    d = carve(d, egg(p, (0, 8, -70), (60, 62, 130)), 5)
    ends = -132 + 7 * np.sin(around * 4 + 1) + 4 * np.abs(x) / 90 - z
    return -melt(-d, -ends * 0.8, 12)


def torso_field(l):
    z, a, b, c = (np.float32(v) for v in zip(*l["torso"]))
    smooth_z = np.linspace(z[0], z[-1], 60)
    kernel = np.hanning(9) / np.hanning(9).sum()

    def curve(v):
        w = np.interp(smooth_z, z, v)
        return np.convolve(np.pad(w, 4, mode="edge"), kernel, "valid")
    curves = curve(a), curve(b), curve(c)

    def field(p):
        h = p[..., 2]
        wa, wb, wc = (np.interp(h, smooth_z, v).astype(np.float32) for v in curves)
        r = (np.abs(p[..., 0] / wa) ** 2.5 + np.abs((p[..., 1] - wc) / wb) ** 2.5) ** 0.4
        return (r - 1) * np.minimum(wa, wb) * 0.92
    return field


def turned(p, pose):
    lean = math.radians(pose["lean"])
    root = np.float32(pose["root"])
    pivot = np.float32((0, 0, 0.95))
    q = p - root - pivot
    c, s = math.cos(-lean), math.sin(-lean)
    return np.stack([q[..., 0], c * q[..., 1] - s * q[..., 2], s * q[..., 1] + c * q[..., 2]], -1) + pivot


def upright(point, pose):
    lean = math.radians(pose["lean"])
    q = np.array(point, float) - (0, 0, 0.95)
    c, s = math.cos(lean), math.sin(lean)
    return np.array([q[0], c * q[1] - s * q[2], s * q[1] + c * q[2]]) + (0, 0, 0.95) + pose["root"]


def sleeve_parts(l, pose):
    shoulder = upright((l["shoulder"], 0.008, 1.372), pose)
    elbow, wrist = np.array(pose["elbow"]), np.array(pose["wrist"])
    slim = 0.93 if l["long"] else 1.0

    def field(q):
        return melt(rod(q, shoulder, elbow, 0.054 * slim, 0.047 * slim), rod(q, elbow, wrist, 0.047 * slim, 0.037 * slim), 0.012)
    return shoulder, elbow, wrist, field


def top_field(l, pose):
    body, (_, elbow, wrist, sleeve) = torso_field(l), sleeve_parts(l, pose)
    way = (wrist - elbow) / np.linalg.norm(wrist - elbow)

    def field(p):
        t, q = turned(p, pose), mirror(p)
        d = body(t)
        hem = 0.940 - 0.45 * t[..., 1] if pose["lean"] else 0.862
        d = melt(d, rod(mirror(t), (0.030, 0.022, 1.462), (l["shoulder"] - 0.012, 0.010, 1.378), 0.036, 0.046), 0.05)
        d = np.maximum(np.maximum(d, hem - t[..., 2]), t[..., 2] - 1.4475 - 0.42 * t[..., 1])
        band = ease(t[..., 2], hem + 0.052, hem + 0.040)
        d += 0.005 * band * (1 - 0.35 * np.abs(np.sin(np.arctan2(t[..., 0], t[..., 1]) * 60)))
        arm = sleeve(q)
        along = (q - np.float32(wrist)) @ np.float32(way)
        arm = np.maximum(arm + 0.004 * ease(along, -0.045, -0.035), along - 0.004)
        folds = 0.0030 * ripple(p, [(0.075, (0.45, 0.45, 1.0)), (0.13, (0.6, 0.6, 1.0))], 11)
        bend = np.exp(-((np.linalg.norm(q - np.float32(elbow), axis=-1) / 0.075) ** 2))
        folds += 0.0036 * bend * ripple(q - np.float32(elbow), [(0.040, (0.25, 0.5, 1.0))], 7)
        d = melt(d, arm, 0.045) + folds * (1 - band)
        return carve(d, rod(t, (0, -0.030, 1.485), (0, 0.030, 1.505), 0.064, 0.064), 0.006)
    return field


def ring_field(pose, r, thick, middle, half):
    def field(p):
        t = turned(p, pose)
        around = np.abs(rod(t, (0, -0.012, 1.40), (0, 0.022, 1.52), r, r - 0.006)) - thick
        return -melt(-around, half - np.abs(t[..., 2] - middle - 0.42 * t[..., 1]), 0.004)
    return field


def pants_field(l, pose):
    a, b = l["hips"]
    r0, r1, r2 = l["thigh"]
    hip, knee, ankle = (np.array(pose[k]) for k in ("hip", "knee", "ankle"))
    sit = pose["lean"] != 0
    hem = ankle + 0.028 * (ankle - knee) / np.linalg.norm(ankle - knee)
    down = (hem - knee) / np.linalg.norm(hem - knee)

    def field(p):
        t, q = turned(p, pose), mirror(p)
        d = egg(t, (0, 0.012, 0.955), (a, b, 0.135))
        d = melt(d, egg(mirror(t), (0.070, 0.040, 0.900), (0.078, 0.078, 0.086)), 0.05)
        thigh, shin = rod(q, hip, knee, r0, r1), np.maximum(rod(q, knee, hem, r1, r2), (q - np.float32(hem)) @ np.float32(down))
        if sit:
            thigh = -melt(-melt(d, thigh, 0.05), p[..., 2] - 0.450, 0.012)
        leg = melt(thigh, shin, 0.02)
        near = np.exp(-((np.linalg.norm(q - np.float32(knee), axis=-1) / 0.09) ** 2))
        low = np.exp(-((np.linalg.norm(q - np.float32(hem), axis=-1) / 0.10) ** 2))
        along = (q - np.float32(knee)) @ np.float32(down)
        leg += 0.0045 * near * ripple(q - np.float32(knee), [(0.055, (0.4, 0.4, 1.0))], 9) + 0.0026 * low * np.sin(along * 170 + q[..., 1] * 45 + q[..., 0] * 30) - 0.003 * low
        d = (leg if sit else melt(d, leg, 0.02)) + 0.0026 * ripple(p, [(0.09, (0.5, 0.5, 1.0)), (0.16, (0.6, 0.6, 1.0))], 23)
        return np.maximum(d, t[..., 2] - 1.02)
    return field


def shoe_fields():
    def outline(p, grow):
        y = p[..., 1]
        wide = np.interp(y, [-0.165, -0.15, -0.10, -0.04, 0.02, 0.07, 0.10], [0.016, 0.034, 0.047, 0.043, 0.036, 0.037, 0.020]) + grow
        bow = np.interp(y, [-0.165, -0.10, -0.02, 0.10], [0.010, 0.004, 0.000, 0.002])
        ends = np.maximum(-0.160 - grow - y, y - 0.100 - grow)
        return np.maximum(np.abs(p[..., 0] + bow) - wide, ends)

    def sole(p):
        d = -melt(-outline(p, 0.0) * 0.9, -(np.abs(p[..., 2] - 0.014) - 0.014), 0.012)
        return d + 0.0008 * np.sin(p[..., 2] * 900)

    def upper(p):
        d = rod(p, (0.0, 0.058, 0.046), (-0.004, -0.108, 0.030), 0.037, 0.033)
        d = melt(d, rod(p, (0, 0.045, 0.05), (0, 0.040, 0.080), 0.038, 0.034), 0.03)
        d = melt(d, egg(p, (-0.006, -0.100, 0.030), (0.045, 0.056, 0.034)), 0.02)
        d = np.maximum(d, -melt(-outline(p, -0.002), -(0.012 - p[..., 2]), 0.004))
        d = carve(d, rod(p, (0, 0.040, 0.092), (0, 0.040, 0.14), 0.029, 0.031), 0.004)
        tongue = np.abs(p[..., 0]) - 0.012
        laces = np.maximum(np.abs(np.sin((p[..., 1] + 0.09) * 215)) - 0.55, 0) * ease(p[..., 1], -0.088, -0.080) * ease(p[..., 1], 0.012, 0.004) * ease(np.abs(p[..., 0]), 0.024, 0.020)
        return np.maximum(d, p[..., 2] - 0.100) - 0.0045 * laces + 0.0012 * np.exp(-((tongue / 0.0015) ** 2)) * ease(p[..., 1], -0.09, -0.08)
    return sole, upper


def hand_field(p):
    f = [((0.027, 0.0, 0.082), 0.066, 0.0084), ((0.0092, 0.001, 0.087), 0.075, 0.0086), ((-0.0088, 0.001, 0.084), 0.069, 0.0082), ((-0.0255, 0.0, 0.076), 0.054, 0.0072)]
    d = slab(p, (0.001, 0.0, 0.045), (0.037, 0.0125, 0.042), 0.0115)
    d = melt(d, rod(p, (0, 0, -0.03), (0, 0, 0.02), 0.0265, 0.027), 0.03)
    fingers = None
    for n, (base, size, r) in enumerate(f):
        at, bend, piece = np.array(base), 0.16 + 0.05 * n, None
        for part, turn, k in ((0.44, bend, 1.0), (0.32, bend + 0.34, 0.95), (0.24, bend + 0.62, 0.86)):
            to = at + size * part * np.array([0.10 * (1.2 - n), math.sin(turn), math.cos(turn)])
            seg = rod(p, at, to, r * k, r * k * 0.93)
            piece = seg if piece is None else melt(piece, seg, 0.002)
            at = to
        fingers = piece if fingers is None else np.minimum(fingers, piece)
    d = melt(d, fingers, 0.010)
    thumb = melt(rod(p, (0.024, 0.004, 0.018), (0.047, 0.012, 0.050), 0.0135, 0.0105), rod(p, (0.047, 0.012, 0.050), (0.053, 0.020, 0.081), 0.0100, 0.0082), 0.003)
    return melt(d, thumb, 0.014)


def skin_colors(obj, l):
    p = np.array([v.co for v in obj.data.vertices])
    q = mirror(p)
    color = np.tile(np.array(l["skin"]), (len(p), 1))

    def tint(target, amount):
        color[:] = color + (np.array(target) - color) * np.clip(amount, 0, 1)[:, None]

    def near(c, r):
        return np.exp(-(np.linalg.norm((q - c) / r, axis=1) ** 2))
    face = p[:, 1] < -20
    tint(l["blush"], 0.42 * near((40, -70, -22), (20, 40, 17)) + 0.30 * near((0, -104, -22), (12, 14, 11)) + 0.25 * near((80, 14, -4), (14, 20, 30)))
    beard = np.array(l["hair"]) * 1.4 + np.array(l["skin"]) * 0.25
    chin = ease(p[:, 2], -30, -52) * ease(p[:, 2], -140, -112) * ease(p[:, 1], 4, -26)
    upper = near((0, -84, -43), (26, 14, 6.5))
    tint(beard, l["beard"] * np.maximum(chin, upper))
    u = q[:, 0] / 25.0
    top, low = -2 * u ** 2 - 56.4 + 9.5 * (1 - u ** 2) - 1.6 * np.exp(-((q[:, 0] / 4.0) ** 2)), -2 * u ** 2 - 56.4 - 11.5 * (1 - u ** 2)
    lips = ease(p[:, 2], low - 1.2, low + 1.0) * ease(p[:, 2], top + 1.2, top - 1.0) * (u < 1) * face * (p[:, 1] < -60)
    tint(l["lips"], 0.92 * lips)
    tint((0.10, 0.02, 0.02), 0.75 * near((6 * l["nose"], -93, -33), (3.4, 9, 3.4)))
    lay = obj.data.color_attributes.new("Color", "FLOAT_COLOR", "POINT")
    lay.data.foreach_set("color", np.c_[color, np.ones(len(p))].astype(np.float32).ravel())


def on_skin(field, points):
    points = np.array(points, np.float32)
    out = points.copy()
    ys = np.linspace(-125, -30, 400, dtype=np.float32)
    for i, (x, _, z) in enumerate(points):
        ray = np.stack([np.full_like(ys, x), ys, np.full_like(ys, z)], -1)
        out[i, 1] = ys[np.argmax(field(ray) < 0)]
    return out


def lip_line(x):
    return -56.3 - 2.0 * (x / 25) ** 2


def shift(points, mood, kind):
    q = mirror(points)
    side = np.sign(points[:, 0])
    out = np.zeros_like(points)

    def near(c, r):
        return np.exp(-(np.linalg.norm((q - c) / r, axis=1) ** 2))[:, None]
    corner = near((25, -73, -56.5), (15, 26, 11))
    lips = near((0, -80, -56), (24, 24, 10))
    if mood == "happy":
        out += corner * (8.5, 3.5, 9.5) + lips * (0, 1.0, -1.6) + near((36, -66, -26), (19, 26, 15)) * (1.0, -5.0, 5.0)
        out += near((31, -84, 36), (26, 20, 9)) * (0, 0, 3.0)
    elif mood == "sad":
        out += corner * (3.0, 1.0, -12.0) + lips * (0, -1.5, 3.0) + near((0, -78, -72), (18, 24, 9)) * (0, -2.0, 3.0)
        inner, outer = near((12, -82, 30), (15, 22, 14)), near((46, -70, 28), (15, 22, 14))
        out += inner * (-3.0, 0, 9.0) + outer * (0, 0, -6.0)
    elif mood == "surprised":
        out += corner * (-7.0, -1.0, 0) + near((30, -80, 30), (40, 24, 12)) * (0, 0, 8.0) + near((0, -60, -88), (50, 50, 24)) * (0, 0, -6.0)
    if mood in OPEN:
        (up, down), off = OPEN[mood], points[:, 2] - lip_line(points[:, 0])
        wide = np.sqrt(np.clip(1 - (points[:, 0] / 25) ** 2, 0, 1)) * (points[:, 1] < -55)
        if kind == "inside":
            out[:, 2] += wide * np.where(off > 0, up, down) * off / 0.4
        else:
            out[:, 2] += wide * np.where(off > 0, up * np.exp(-((off / 12) ** 2)), -down * np.exp(-((off / 20) ** 2))) * ease(np.abs(off), 0, 1.5)
            out[:, 1] += 16 * wide * ease(np.abs(off), 1.8, 0.4)
    lid = np.linalg.norm(q - EYE, axis=1)
    if kind in ("skin", "lash"):
        rel = q - EYE
        front = ease(rel[:, 1], -4, -9) * ease(lid, 21, 16.5)
        close = CLOSE[mood]
        upper = front * ease(rel[:, 2], -1.0, 3.0) * ease(rel[:, 2], 19, 9)
        lower = front * ease(rel[:, 2], 1.0, -2.5) * ease(rel[:, 2], -16, -8)
        line_up = 1.4 * rel[:, 0] / 14.5 + LID_UP * np.maximum(1 - (rel[:, 0] / 14.5) ** 2, 0)
        line_low = 1.4 * rel[:, 0] / 14.5 - LID_LOW * np.maximum(1 - (rel[:, 0] / 14.5) ** 2, 0)
        fall = -upper * close[0] * (line_up - line_low) + lower * close[1] * (line_up - line_low)
        flat = np.sqrt(np.maximum(lid ** 2 - rel[:, 0] ** 2 - (rel[:, 2] + fall) ** 2, 9))
        out[:, 2] += fall
        out[:, 1] += np.where(upper + lower > 0, -flat - rel[:, 1], 0) * np.clip(upper + lower, 0, 1)
    out[:, 0] *= np.where(side == 0, 0, side)
    return out


def finish(obj, matrix, kind=None):
    if kind:
        local = np.array([v.co for v in obj.data.vertices])
        obj.shape_key_add(name="Basis")
        for mood in film_people.MOODS[1:]:
            key = obj.shape_key_add(name=mood)
            key.value = 0
            key.data.foreach_set("co", (local + shift(local, mood, kind)).astype(np.float32).ravel())
    obj.data.transform(matrix, shape_keys=True)
    if matrix.determinant() < 0:
        obj.data.flip_normals()
    return obj


def frame(origin, along, palm):
    f = np.array(along, float) / np.linalg.norm(along)
    n = np.array(palm, float) - f * np.dot(palm, f)
    n /= np.linalg.norm(n)
    t = np.cross(n, f)
    m = np.eye(4)
    m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = t, n, f, origin
    return Matrix(m.tolist())


def eyeball(name, l, mat):
    rings, sides = [0, 5, 11.5, 13, 20, 27.5, 30, 45, 70, 100], 32
    turn = np.linspace(0, 2 * math.pi, sides, endpoint=False)
    points = [np.array([[0, -1, 0]])]
    for ring in rings[1:]:
        a = math.radians(ring)
        points.append(np.stack([math.sin(a) * np.cos(turn), np.full(sides, -math.cos(a)), math.sin(a) * np.sin(turn)], -1))
    quads = [(0, 1 + j, 1 + (j + 1) % sides) for j in range(sides)]
    for i in range(len(rings) - 2):
        quads += [(1 + i * sides + j, 1 + (i + 1) * sides + j, 1 + (i + 1) * sides + (j + 1) % sides, 1 + i * sides + (j + 1) % sides) for j in range(sides)]
    obj = raw(name, np.concatenate(points) * 14.0, quads, mat)
    a = np.degrees(np.arccos(np.clip(-np.concatenate(points)[:, 1], -1, 1)))
    iris = np.array(l["iris"])
    color = np.where(a[:, None] < 12, 0.004, np.where(a[:, None] < 28, iris * (0.7 + 0.9 * ease(a, 24, 13)[:, None]), 0.0))
    color = np.where(a[:, None] >= 28, np.where(a[:, None] < 31, iris * 0.35, (0.80, 0.77, 0.74)), color)
    lay = obj.data.color_attributes.new("Color", "FLOAT_COLOR", "POINT")
    lay.data.foreach_set("color", np.c_[color, np.ones(len(color))].astype(np.float32).ravel())
    return obj


def tinted(name, rough, **extra):
    mat = paint(name, (1, 1, 1), rough, **extra)
    node = mat.node_tree.nodes.new("ShaderNodeVertexColor")
    node.layer_name = "Color"
    mat.node_tree.links.new(node.outputs["Color"], mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"])
    return mat


def build_head(l, pose):
    skin, hair, dark = tinted("Skin", 0.5), paint("Hair", l["hair"], 0.55), paint("Lash", (0.012, 0.008, 0.006), 0.5)
    lean = Matrix.Rotation(math.radians(pose["lean"]) * 0.3, 4, "X")
    at = Matrix.Translation(upright(HEAD, pose)) @ lean @ Matrix.Scale(0.001, 4)
    field = head_field(l)
    head = solid("Head", field, (-92, -124, -186), (92, 116, 116), 1.6, skin, 22000)
    skin_colors(head, l)
    finish(head, at, "skin")
    shape = long_hair if l["long"] else short_hair
    finish(solid("Hair", shape, (-112, -100, -160), (112, 132, 140), 2.0, hair, 16000), at)
    mouth = on_skin(field, [(x, 0, lip_line(x)) for x in np.linspace(-25, 25, 25)]) + (0, 1.0, 0)
    finish(tube("Mouth", mouth, 0.9 + 0.35 * np.cos(np.linspace(-1.5, 1.5, 25)), paint("MouthLine", np.array(l["lips"]) * 0.22, 0.6)), at, "line")
    rows = np.array([1, 0.4, -0.1, -0.35, -0.36, -0.7, -1])
    inside = np.concatenate([mouth[2:-2] + (0, 5.0, 0.4 * v) for v in rows])
    teeth = raw("Teeth", inside, [(i * 21 + j, i * 21 + j + 1, i * 21 + j + 22, i * 21 + j + 21) for i in range(6) for j in range(20)], tinted("Teeth", 0.25))
    white = np.where(np.repeat(rows, 21)[:, None] > -0.355, (0.82, 0.79, 0.73), (0.16, 0.03, 0.03))
    teeth.data.color_attributes.new("Color", "FLOAT_COLOR", "POINT").data.foreach_set("color", np.c_[white, np.ones(len(white))].astype(np.float32).ravel())
    finish(teeth, at, "inside")
    eyes = tinted("Eye", 0.06)
    for side, sign in (("L", 1), ("R", -1)):
        ball_ = eyeball("Eye" + side, l, eyes)
        finish(ball_, at @ Matrix.Translation(EYE * (sign, 1, 1)) @ Matrix.Rotation(math.radians(-2.0 * sign), 4, "Z"))
        us = np.linspace(-1.0, 1.0, 21)
        for name, rise, r in (("LidsUp", LID_UP, l["lash"]), ("LidsLow", -LID_LOW, l["lash"] * 0.35)):
            x, z = us * 14.5, 1.4 * us + rise * (1 - us ** 2)
            y = -np.sqrt(np.maximum(15.4 ** 2 - x ** 2 - z ** 2, 4))
            line = EYE + np.stack([x, y, z], -1)
            finish(tube(name + side, line * (sign, 1, 1), r * (0.55 + 0.6 * np.sqrt(np.maximum(1 - us ** 2, 0))), dark), at, "lash")
        arc = np.linspace(0, 1, 15)
        line = on_skin(field, np.stack([sign * (13 + 37 * arc), 0 * arc, BROW + 2.5 * np.sin(arc * 2.5) - 2.0 * arc], -1)) + (0, 0.6, 0)
        brow = tube("Brow" + side, line, l["brow"] * (0.35 + 0.65 * np.sin(np.clip(arc * 1.15 + 0.35, 0, 1.45) * 2.05)) * np.linspace(1.05, 0.55, 15), hair)
        finish(brow, at, "line")


def build(look, pose_name):
    l, pose = LOOKS[look], POSES[pose_name]
    build_head(l, pose)
    skin = paint("SkinHands", l["skin"], 0.5)
    top, under, pants = paint("Sweater", l["top"], 0.88), paint("Shirt", l["under"], 0.8), paint("Pants", l["pants"], 0.85)
    upper, sole = paint("Shoes", l["shoes"], 0.55), paint("Soles", (0.80, 0.78, 0.74), 0.6)
    sit = pose_name == "sit"
    low, high = (0.42, 1.18) if sit else (0.84, 1.53)
    solid("Top", top_field(l, pose), (-0.33, -0.24, low), (0.33, 0.30 if sit else 0.17, high), 0.004, top, 17000)
    neck = (-0.10, -0.13, 1.00 if sit else 1.38), (0.10, 0.26 if sit else 0.13, 1.18 if sit else 1.53)
    solid("Collar", ring_field(pose, 0.0665, 0.0050, 1.4490, 0.0105), *neck, 0.0025, top, 5000)
    solid("Shirt", ring_field(pose, 0.0615, 0.0042, 1.4580, 0.0110), *neck, 0.0025, under, 3000)
    solid("Pants", pants_field(l, pose), (-0.24, -0.47, 0.02), (0.24, 0.30, 0.70) if sit else (0.24, 0.17, 1.03), 0.005, pants, 14000)
    wrist = pose["wrist"]
    sole_f, upper_f = shoe_fields()
    out = math.radians(6)
    for side, sign in (("L", 1), ("R", -1)):
        flip = Matrix.Diagonal((sign, 1, 1, 1))
        hand = solid("Hand" + side, hand_field, (-0.06, -0.04, -0.045), (0.08, 0.10, 0.19), 0.0020, skin, 5000)
        finish(hand, flip @ frame(wrist, pose["point"], pose["palm"]) @ Matrix.Scale(l["hand"], 4))
        put = flip @ Matrix.Translation((*pose["ankle"][:2], 0)) @ Matrix.Rotation(out, 4, "Z") @ Matrix.Translation((0, -0.04, 0))
        finish(solid(f"Shoe{side}Up", upper_f, (-0.06, -0.18, -0.01), (0.06, 0.12, 0.13), 0.0025, upper, 5000), put)
        finish(solid(f"Shoe{side}Sole", sole_f, (-0.06, -0.18, -0.01), (0.06, 0.12, 0.04), 0.0025, sole, 2500), put)


def shares(name, p, l, pose):
    x, y, z = p.T
    if name.startswith(("Hand", "Shoe")):
        side = name[4]
        toe = ease(-y, 0.065, 0.105)
        return {f"forearm.{side}": np.ones(len(p))} if name.startswith("Hand") else {f"foot.{side}": 1 - toe, f"toe.{side}": toe}
    left = ease(x, -0.02, 0.02)
    if name == "Pants":
        hips, shin = ease(z, 0.83, 0.97), ease(z, 0.57, 0.43)
        out = {"pelvis": hips}
        for side, mine in (("L", left), ("R", 1 - left)):
            out |= {f"thigh.{side}": (1 - hips) * (1 - shin) * mine, f"shin.{side}": (1 - hips) * shin * mine}
        return out
    if name == "Top":
        _, elbow, wrist, sleeve = sleeve_parts(l, pose)
        arm = ease(torso_field(l)(p) - sleeve(mirror(p)), -0.045, 0.045)
        way = (wrist - elbow) / np.linalg.norm(wrist - elbow)
        low = ease((mirror(p) - elbow) @ way, -0.05, 0.05)
        up, mid = ease(z, 1.08, 1.24), ease(z, 0.93, 1.08)
        out = {"chest": (1 - arm) * up, "spine": (1 - arm) * (1 - up) * mid, "pelvis": (1 - arm) * (1 - up) * (1 - mid)}
        for side, mine in (("L", left), ("R", 1 - left)):
            out |= {f"upperarm.{side}": arm * (1 - low) * mine, f"forearm.{side}": arm * low * mine}
        return out
    if name in ("Collar", "Shirt"):
        return {"chest": np.ones(len(p))}
    head = ease(z, 1.42, 1.50) if name == "Head" else np.ones(len(p))
    return {"head": head, "chest": 1 - head}


def add_bones(l, pose):
    shoulder, elbow, wrist, _ = sleeve_parts(l, pose)
    hip, knee, ankle = (np.array(pose[k]) for k in ("hip", "knee", "ankle"))
    ball, tip = np.array((ankle[0], *film_people.BALL)), np.array((ankle[0], -0.16, 0.0))
    spots = {"pelvis": ((0, 0, 0.93), (0, 0, 1.04), None), "spine": ((0, 0, 1.04), (0, 0, 1.18), "pelvis"),
             "chest": ((0, 0, 1.18), (0, 0, 1.44), "spine"), "head": ((0, 0.018, 1.45), (0, 0.018, 1.70), "chest")}
    for side, sign in (("L", 1), ("R", -1)):
        for bone, a, b, parent in (("upperarm", shoulder, elbow, "chest"), ("forearm", elbow, wrist, "upperarm"), ("thigh", hip, knee, "pelvis"),
                                   ("shin", knee, ankle, "thigh"), ("foot", ankle, ball, "shin"), ("toe", ball, tip, "foot")):
            spots[f"{bone}.{side}"] = np.array(a) * (sign, 1, 1), np.array(b) * (sign, 1, 1), parent if parent in ("chest", "pelvis") else f"{parent}.{side}"
    meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    rig = bpy.data.objects.new("Person", bpy.data.armatures.new("Bones"))
    bpy.context.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="EDIT")
    for name, (a, b, parent) in spots.items():
        bone = rig.data.edit_bones.new(name)
        bone.head, bone.tail = a, b
        bone.parent = rig.data.edit_bones[parent] if parent else None
    bpy.ops.object.mode_set(mode="OBJECT")
    for obj in meshes:
        obj.parent = rig
        obj.modifiers.new("Bones", "ARMATURE").object = rig
        for bone, amount in shares(obj.name, np.array([v.co for v in obj.data.vertices]), l, pose).items():
            group = obj.vertex_groups.new(name=bone)
            for i in np.flatnonzero(amount > 0.002):
                group.add([int(i)], float(amount[i]), "REPLACE")
    return rig


def clear():
    bpy.data.batch_remove([*bpy.data.objects, *bpy.data.meshes, *bpy.data.materials, *bpy.data.armatures])


def export(look, pose_name):
    clear()
    build(look, pose_name)
    if pose_name == "stand":
        add_bones(LOOKS[look], POSES[pose_name])
    else:
        root = bpy.data.objects.new("Person", None)
        bpy.context.collection.objects.link(root)
        for obj in [o for o in bpy.data.objects if o.type == "MESH"]:
            obj.parent = root
    out = film_people.model(look, pose_name)
    out.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=str(out), export_format="GLB", export_animations=False, export_morph_normal=False, export_yup=True)
    print(f"wrote {out} ({out.stat().st_size / 1e6:.1f} MB)")


def flat(name, points, faces, mat):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(points, [], faces)
    mesh.materials.append(mat)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    return obj


def label(words, at, size, mat):
    text = bpy.data.objects.new(words, bpy.data.curves.new(words, "FONT"))
    text.data.body, text.data.size, text.data.align_x = words, size, "CENTER"
    text.data.materials.append(mat)
    text.location, text.rotation_euler = at, (math.pi / 2, 0, 0)
    bpy.context.collection.objects.link(text)


def shoot(path, eye, target, lens, size):
    scene = bpy.context.scene
    ink = paint("Ground", (0.50, 0.46, 0.41), 0.8)
    flat("Ground", [(-30, -30, 0), (30, -30, 0), (30, 30, 0), (-30, 30, 0)], [(0, 1, 2, 3)], ink)
    for at, power, wide in (((-3.5, -5, 4.2), 330, 3.0), ((4.5, -2, 3.4), 160, 2.5), ((0, 4, 4), 260, 4.0)):
        lamp = bpy.data.objects.new("Lamp", bpy.data.lights.new("Lamp", "AREA"))
        lamp.data.energy, lamp.data.size, lamp.location = power, wide, at
        lamp.rotation_euler = (Vector((0, 0, 1)) - lamp.location).to_track_quat("-Z", "Y").to_euler()
        scene.collection.objects.link(lamp)
    scene.world = bpy.data.worlds.new("World")
    back = scene.world.node_tree.nodes["Background"]
    back.inputs["Color"].default_value, back.inputs["Strength"].default_value = (0.72, 0.78, 0.86, 1), 0.45
    cam = scene.camera = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
    cam.location, cam.data.lens = eye, lens
    cam.rotation_euler = (Vector(target) - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(cam)
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "OPTIX"
    prefs.get_devices()
    for device in prefs.devices:
        device.use = device.type == "OPTIX"
    scene.render.engine, scene.cycles.device, scene.cycles.samples = "CYCLES", "GPU", 128
    scene.render.resolution_x, scene.render.resolution_y = size
    scene.view_settings.view_transform = "AgX"
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    image = bpy.data.images.load(str(path))
    pixels = np.array(image.pixels[:], np.float32).reshape(size[1], size[0], 4)
    bpy.data.images.remove(image)
    return pixels


def sheet(out):
    foot = ast.literal_eval(re.search(r"^FOOT = (.+)$", (film_people.ROOT / "sim" / "python" / "people.py").read_text(), re.MULTILINE)[1])
    parts = [out.with_name(f"{out.stem}_{n}.tmp.png") for n in range(3)]
    clear()
    ink, blue = paint("Ink", (0.02, 0.02, 0.03), 1.0), paint("SimBox", (0.02, 0.20, 0.75), 0.6)
    spots = [(look, what, (i - 2.5) * 1.16) for i, (look, what) in enumerate((look, what) for look in LOOKS for what in ("standing", "walking", "sitting"))]
    for look, what, x in spots:
        turn = math.radians({"standing": -18, "walking": -62, "sitting": -40}[what])
        rig = film_people.load(look, "sit" if what == "sitting" else "stand")
        film_people.place(rig, x, 0, turn)
        if what == "walking":
            way, speed = np.array([math.sin(turn), -math.cos(turn)]), 1.2
            film_people.walk(rig, [k * 3 for k in range(41)], [[x + way[0] * (k - 22) * 0.1 * speed, way[1] * (k - 22) * 0.1 * speed, turn] for k in range(41)])
        x0, z0, x1, z1 = foot["sit" if what == "sitting" else "stand"]
        rim, corners = 0.008, [(x0, -z0), (x1, -z0), (x1, -z1), (x0, -z1)]
        inner = [(px - math.copysign(rim, px), py - math.copysign(rim, py)) for px, py in corners]
        outline = flat("SimBox", [(*p, 0.002) for p in corners + inner], [(i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i) for i in range(4)], blue)
        outline.location, outline.rotation_euler = (x, 0, 0), (0, 0, turn)
        if what == "sitting":
            bpy.ops.mesh.primitive_cube_add(size=1, location=(x - 0.09 * math.sin(turn), 0.09 * math.cos(turn), 0.2245), rotation=(0, 0, turn), scale=(0.44, 0.38, 0.449))
            bpy.context.object.data.materials.append(paint("Stool", (0.30, 0.19, 0.11), 0.6))
        label(f"{look}, {what}", (x * 0.9, -0.95, 0.035), 0.09, ink)
    bpy.context.scene.frame_set(66)
    top = shoot(parts[0], (0, -8.6, 1.75), (0, 0, 0.80), 42, (2000, 760))
    rows = []
    for look, part in zip(LOOKS, parts[1:]):
        clear()
        ink = paint("Ink", (0.02, 0.02, 0.03), 1.0)
        for i, word in enumerate(film_people.MOODS):
            rig = film_people.load(look)
            film_people.place(rig, (i - 1.5) * 0.60, 0.0, math.radians(-10))
            film_people.mood(rig, word)
            label(f"{look}, {word}", ((i - 1.5) * 0.585, -0.30, 1.345), 0.035, ink)
        rows.append(shoot(part, (0, -8.6, 1.62), (0, 0, 1.545), 128, (2000, 480)))
    both = bpy.data.images.new("Sheet", 2000, 1720)
    both.pixels.foreach_set(np.concatenate([*rows[::-1], top]).ravel())
    both.filepath_raw, both.file_format = str(out), "PNG"
    both.save()
    for part in parts:
        part.unlink()
    models = [film_people.model(look, pose) for look in LOOKS for pose in POSES]
    out.with_name(out.name + ".proof.txt").write_text("\n".join(
        [f"made by: blender --python sim/blender/{pathlib.Path(__file__).name} -- --sheet {out.name}", *(f"from: {m.relative_to(film_people.ROOT).as_posix()}" for m in models),
         "shows: both film adults standing, walking at 1.2 m/s and sitting on a 0.45 m seat, then each mood. The blue outline is the floor box people.py gives a person."]) + "\n", newline="\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", choices=sorted(LOOKS))
    ap.add_argument("--sheet")
    ap.add_argument("--no-models", action="store_true")
    a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    if not a.no_models:
        for look in a.only or LOOKS:
            for pose_name in POSES:
                export(look, pose_name)
    if a.sheet:
        sheet(pathlib.Path(a.sheet).resolve())


if __name__ == "__main__":
    main()
