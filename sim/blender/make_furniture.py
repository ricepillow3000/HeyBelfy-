"""Builds the furniture kit for Belfy's home: 56 glb files in sim/godot/models/furniture/.

Run: blender -b --factory-startup --python-exit-code 1 --python sim/blender/make_furniture.py -- [piece names, or none for all]
Every glb has the same rules: glTF Y is up, width is on X, depth is on Z, the back (the wall side) is toward -Z,
and the origin is the middle of the footprint on the floor. In Blender that means the back is +Y.
The desk chair is an exception: its wall is its desk's wall, so its seat faces -Z (the desk) and its backrest is on the +Z side.
The reading chair is not: it stands with its back to its wall, so its backrest is on -Z and its seat faces +Z.
Decor that sits on a piece shares that piece's origin, so Godot places it with the host's transform:
books sit inside the bookshelf box, figures inside the figure_shelf box, the monitor (toward the back) and the keyboard
(toward the front) stand on the desk top at y 0.75, the lamp stands on the nightstand top at y 0.55.
The wall pieces (poster, wall_art, coat_hooks, towel_rail) have their origin at the middle of the bottom edge on the wall plane, and the rug is centered for Godot to scale.
The tv, wall_cabinet, range_hood and hanging_lamp start at their own underside: lift them to the height in the README.
Each piece is one object with one mesh and no node transforms. Sizes and sources: sim/godot/models/furniture/README.md.
Renders (800 x 800, Cycles, with the real textures when sim/godot/textures has them) go to sim/runs/furniture/<type>.png, plus figures_close.png to see the faces.
"""
import math
import os
import pathlib
import sys
from itertools import product

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector, noise

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from textures import apply_set_materials

ROOT = pathlib.Path(__file__).resolve().parents[2]
RENDERS = ROOT / "sim" / "runs" / "furniture"

bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete()


def material(name, color, roughness=0.6, alpha=1.0, glow=0.0, metal=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*color, 1)
    mat.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = roughness
    if alpha < 1:
        mat.node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = alpha
    if metal:
        mat.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = metal
    if glow:
        mat.node_tree.nodes["Principled BSDF"].inputs["Emission Color"].default_value = (*color, 1)
        mat.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = glow
    mat.diffuse_color[:] = (*color, 1)
    return mat


WOOD = material("wood_oak", (0.62, 0.45, 0.28))
WALNUT = material("wood_walnut", (0.30, 0.19, 0.12))
PAINTED = material("painted_white", (0.93, 0.93, 0.91))
CERAMIC = material("ceramic_white", (0.95, 0.95, 0.96), 0.2)
WHITE = material("White", (0.93, 0.93, 0.91))
FABRIC = material("fabric", (0.36, 0.52, 0.78), 0.9)
RUG = material("rug", (0.36, 0.52, 0.78), 0.9)
BLUE = material("Blue", (0.36, 0.52, 0.78), 0.9)
BLANKET = material("Blanket", (0.93, 0.55, 0.62), 0.9)
DARK = material("Dark", (0.13, 0.13, 0.15))
METAL = material("metal_brushed", (0.62, 0.63, 0.68), 0.3)
SCREEN = material("Screen", (0.12, 0.25, 0.45), 0.2)
MIRROR = material("Mirror", (0.72, 0.84, 0.9), 0.05)
SHADE = material("Shade", (1.0, 0.93, 0.75), 0.9)
SKIN = material("Skin", (1.0, 0.85, 0.74))
EYE = material("Eye", (0.05, 0.05, 0.12), 0.2)
SHINE = material("Shine", (1.0, 1.0, 1.0), 0.2)
GLASS = material("glass", (0.80, 0.90, 0.92), 0.03, alpha=0.07)
WATER = material("water", (0.30, 0.62, 0.72), 0.05, alpha=0.08)
BULB = material("bulb", (1.0, 0.86, 0.62), 0.4, glow=4.0)
BLACK = material("black_gloss", (0.015, 0.015, 0.02), 0.06)
OFF = material("screen", (0.012, 0.013, 0.018), 0.08)
COAL = material("black_plastic", (0.025, 0.025, 0.028), 0.45)
SILVER = material("mirror", (0.92, 0.94, 0.95), 0.02, metal=1.0)
BACKDROP = material("tank_back", (0.02, 0.10, 0.20), 0.5)
STEEL_SIDE = material("steel_side", (0.30, 0.31, 0.33), 0.45)
MARBLE = material("stone_marble", (0.86, 0.85, 0.83), 0.25)
SOIL = material("soil", (0.09, 0.055, 0.035), 0.95)
GRAVEL = material("gravel", (0.62, 0.50, 0.36), 0.8)
PEBBLE = material("pebble", (0.80, 0.76, 0.68), 0.7)
STONE = material("stone", (0.27, 0.27, 0.28), 0.85)
LEAVES = [material("leaf", (0.055, 0.20, 0.055), 0.4), material("leaf_young", (0.20, 0.40, 0.09), 0.4)]
RING = material("dock_ring", (0.2, 0.8, 1.0), glow=3.0)
FISH = [material("fish", (0.95, 0.32, 0.04), 0.35), material("fish_gold", (0.95, 0.62, 0.10), 0.35)]
BOOKS = [material(f"Book{i}", c, 0.8) for i, c in enumerate([(0.75, 0.2, 0.2), (0.2, 0.4, 0.7), (0.25, 0.6, 0.35), (0.9, 0.7, 0.2),
                                                             (0.5, 0.3, 0.6), (0.9, 0.5, 0.2)])]
HAIRS = [material(f"Hair{i}", c) for i, c in enumerate([(0.95, 0.5, 0.7), (0.3, 0.5, 0.95), (0.98, 0.85, 0.35), (0.6, 0.35, 0.85),
                                                        (0.15, 0.12, 0.2), (0.2, 0.75, 0.7)])]
OUTFITS = [material(f"Outfit{i}", c) for i, c in enumerate([(0.95, 0.95, 0.98), (0.85, 0.2, 0.25), (0.3, 0.7, 0.4), (0.98, 0.8, 0.25),
                                                            (0.95, 0.55, 0.2), (0.9, 0.5, 0.75), (0.45, 0.3, 0.75)])]
LEVELS = [0.02 + 0.35 * k for k in range(6)]


class Piece:
    def __init__(self):
        self.bm = bmesh.new()
        self.mats = []

    def tag(self, verts, mat, smooth=False):
        if mat not in self.mats:
            self.mats.append(mat)
        for face in {f for v in verts for f in v.link_faces}:
            face.material_index = self.mats.index(mat)
            face.smooth = smooth

    def box(self, mat, c, s, spin=0.0, axis="Z"):
        verts = bmesh.ops.create_cube(self.bm, size=1.0)["verts"]
        turn = Matrix.Rotation(spin, 3, axis)
        for v in verts:
            v.co = Vector(c) + turn @ Vector((v.co.x * s[0], v.co.y * s[1], v.co.z * s[2]))
        self.tag(verts, mat)

    def cyl(self, mat, c, r, h, top=None):
        verts = bmesh.ops.create_cone(self.bm, cap_ends=True, segments=20, radius1=r, radius2=r if top is None else top, depth=h)["verts"]
        for v in verts:
            v.co += Vector(c)
        self.tag(verts, mat, smooth=True)

    def ball(self, mat, c, radii):
        verts = bmesh.ops.create_uvsphere(self.bm, u_segments=16, v_segments=10, radius=1.0)["verts"]
        for v in verts:
            v.co = Vector(c) + Vector((v.co.x * radii[0], v.co.y * radii[1], v.co.z * radii[2]))
        self.tag(verts, mat, smooth=True)

    def finish(self, size=None, at=None):
        """Stretches the parts to the exact size on the axes given, then moves the lowest corner to `at`."""
        low = [min(v.co[i] for v in self.bm.verts) for i in range(3)]
        high = [max(v.co[i] for v in self.bm.verts) for i in range(3)]
        for v in self.bm.verts:
            for i in range(3):
                want = (size or (None,) * 3)[i]
                shift = at[i] - low[i] if at else 0.0
                v.co[i] = low[i] + (v.co[i] - low[i]) * (want / (high[i] - low[i]) if want else 1.0) + shift
        self.bm.normal_update()
        uv = self.bm.loops.layers.uv.new("UVMap")
        for face in self.bm.faces:
            main = max(range(3), key=lambda i: abs(face.normal[i]))
            across, up = [i for i in range(3) if i != main]
            for loop in face.loops:
                loop[uv].uv = (loop.vert.co[across], loop.vert.co[up])
        mesh = bpy.data.meshes.new("piece")
        self.bm.to_mesh(mesh)
        self.bm.free()
        for mat in self.mats:
            mesh.materials.append(mat)
        obj = bpy.data.objects.new("piece", mesh)
        bpy.context.collection.objects.link(obj)
        return obj

    def fit(self, w, d, h):
        return self.finish((w, d, h), (-w / 2, -d / 2, 0))


UP = Matrix.Rotation(math.pi / 2, 3, "X")
FLAT = Matrix.Identity(3)


def bend(points, r, n=5):
    points = [Vector(q) for q in points]
    out = [points[0]]
    for a, b, c in zip(points, points[1:], points[2:]):
        start, end = (b + (q - b).normalized() * min(r, (q - b).length / 2) for q in (a, c))
        out += [start * (1 - t) ** 2 + b * 2 * t * (1 - t) + end * t * t for t in (i / n for i in range(n + 1))]
    return [*out, points[-1]]


def loop(hx, hy, r, n=4):
    turns = [(sx * (hx - r), sy * (hy - r), q) for q, (sx, sy) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1)))]
    ring = [(x + r * math.cos(a), y + r * math.sin(a)) for x, y, q in turns for a in ((q + i / n) * math.pi / 2 for i in range(n + 1))]
    return [*ring, ring[0]]


def around(n):
    return [2 * math.pi * k / n for k in range(n)]


def hoop(r, z, n=40):
    return [(r * math.cos(a), r * math.sin(a), z) for a in (*around(n), 0)]


class Soft(Piece):
    """A piece whose parts all have rounded edges, for things people look at up close."""

    def add(self, part, mat):
        part.normal_update()
        for face in part.faces:
            face.smooth = True
        for edge in part.edges:
            edge.smooth = edge.calc_face_angle(0) < 0.9
        mesh = bpy.data.meshes.new("part")
        part.to_mesh(mesh)
        size = [max(v.co[i] for v in part.verts) - min(v.co[i] for v in part.verts) for i in range(3)]
        grain = self.bm.faces.layers.int.get("grain") or self.bm.faces.layers.int.new("grain")
        part.free()
        first = len(self.bm.faces)
        self.bm.from_mesh(mesh)
        bpy.data.meshes.remove(mesh)
        if mat not in self.mats:
            self.mats.append(mat)
        self.bm.faces.ensure_lookup_table()
        for face in self.bm.faces[first:]:
            face.material_index = self.mats.index(mat)
            face[grain] = size.index(max(size)) if mat in (WOOD, WALNUT) else -1

    def rounded(self, part, mat, c, turn, r, corner=0.0):
        if corner:
            tall = [e for e in part.edges if abs(e.verts[0].co.z - e.verts[1].co.z) > 1e-6]
            bmesh.ops.bevel(part, geom=tall, offset=corner, segments=5, profile=0.5, affect="EDGES")
        part.normal_update()
        bmesh.ops.bevel(part, geom=[e for e in part.edges if e.calc_face_angle(0) > 0.6], offset=r, segments=2, profile=0.5, affect="EDGES")
        for v in part.verts:
            v.co = Vector(c) + turn @ v.co
        self.add(part, mat)

    def box(self, mat, c, s, spin=0.0, axis="Z", r=0.005, corner=0.0, warp=None):
        part = bmesh.new()
        for v in bmesh.ops.create_cube(part, size=1.0)["verts"]:
            v.co = Vector(a * b for a, b in zip(v.co, s))
            if warp:
                v.co = warp(v.co)
        self.rounded(part, mat, c, Matrix.Rotation(spin, 3, axis), min(r, 0.45 * min(s)), corner)

    def frame(self, mat, c, outer, hole, depth, turn=UP, r=0.003, corner=0.0):
        part = bmesh.new()
        x, y, w, h = hole
        big, small = (0, 0, outer[0] / 2, outer[1] / 2), (x, y, w / 2, h / 2)
        rows = [[part.verts.new((mx + sx * hx, my + sy * hy, z)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
                for (mx, my, hx, hy), z in ((big, -depth / 2), (big, depth / 2), (small, depth / 2), (small, -depth / 2))]
        for one, two in zip(rows, rows[1:] + rows[:1]):
            for i in range(4):
                part.faces.new((one[i], one[(i + 1) % 4], two[(i + 1) % 4], two[i]))
        self.rounded(part, mat, c, turn, r, corner)

    def loft(self, mat, rings, cap=True, closed=True):
        part = bmesh.new()
        rows = [[part.verts.new(q) for q in ring] for ring in rings]
        for one, two in zip(rows, rows[1:]):
            for i in range(len(one) if closed else len(one) - 1):
                k = (i + 1) % len(one)
                part.faces.new((one[i], one[k], two[k], two[i]))
        if cap:
            part.faces.new(rows[0][::-1])
            part.faces.new(rows[-1])
        bmesh.ops.remove_doubles(part, verts=part.verts[:], dist=1e-5)
        bmesh.ops.recalc_face_normals(part, faces=part.faces[:])
        self.add(part, mat)

    def rod(self, mat, points, r, segs=8):
        points = [Vector(q) for q in points]
        sizes = r if isinstance(r, list) else [r] * len(points)
        shut = (points[0] - points[-1]).length < 1e-6
        rings, side = [], None
        for i, q in enumerate(points):
            on, back = (points[1], points[-2]) if shut and i in (0, len(points) - 1) else (points[min(i + 1, len(points) - 1)], points[max(i - 1, 0)])
            way = (on - back).normalized()
            side = way.orthogonal().normalized() if side is None else (side - way * side.dot(way)).normalized()
            rings.append([q + (side * math.cos(a) + way.cross(side) * math.sin(a)) * sizes[i] for a in around(segs)])
        self.loft(mat, rings, cap=not shut)

    def turned(self, mat, c, profile, segs=28, way=(0, 0, 1)):
        tilt = Vector(way).to_track_quat("Z", "Y").to_matrix()
        self.loft(mat, [[Vector(c) + tilt @ Vector((r * math.cos(a), r * math.sin(a), z)) for a in around(segs)] for r, z in profile], cap=False)

    def cushion(self, mat, c, s, r=0.04, crown=0.015, turn=FLAT, seam=True, n=6):
        half = [e / 2 for e in s]
        r = min(r, 0.95 * min(half))
        cuts = []
        for h in half:
            edge = [h - r + r * k for k in (1, 0.6, 0.3, 0)]
            cuts.append([*edge, *((h - r) * (1 - 2 * k / n) for k in range(1, n)), *(-e for e in edge[::-1])])
        part, seen = bmesh.new(), {}

        def vert(q):
            key = tuple(round(e, 6) for e in q)
            if key not in seen:
                core = Vector(max(r - h, min(h - r, e)) for e, h in zip(q, half))
                co = core + (Vector(q) - core).normalized() * r
                puff = crown * (1 - (co.x / half[0]) ** 2) * (1 - (co.y / half[1]) ** 2) + 0.003 * noise.noise(co * 6 + Vector(c) * 9)
                co.z += puff * co.z / half[2]
                for i, k in ((0, 1), (1, 0)):
                    co[i] *= 1 + 0.004 / half[i] * (1 - (co[k] / half[k]) ** 2) * (1 - 0.8 * (co.z / half[2]) ** 2)
                seen[key] = part.verts.new(Vector(c) + turn @ co)
            return seen[key]

        for axis, sign in product(range(3), (-1, 1)):
            one, two = [i for i in range(3) if i != axis]
            for a, b in product(zip(cuts[one], cuts[one][1:]), zip(cuts[two], cuts[two][1:])):
                quad = []
                for i, j in ((0, 0), (1, 0), (1, 1), (0, 1)):
                    q = [0.0] * 3
                    q[axis], q[one], q[two] = sign * half[axis], a[i], b[j]
                    quad.append(vert(q))
                part.faces.new(quad)
        bmesh.ops.recalc_face_normals(part, faces=part.faces[:])
        self.add(part, mat)
        if seam:
            inset = r * (1 - math.sqrt(0.5))
            for side in (-1, 1):
                self.rod(mat, [Vector(c) + turn @ Vector((x, y, side * (half[2] - inset))) for x, y in loop(half[0] - inset, half[1] - inset, r - inset)], 0.0045, 6)

    def pillow(self, mat, c, s, turn, n=12):
        steps = [2 * i / n - 1 for i in range(n + 1)]
        for side in (-1, 1):
            self.loft(mat, [[Vector(c) + turn @ Vector((s[0] / 2 * u * (0.94 + 0.06 * v * v), s[1] / 2 * v * (0.94 + 0.06 * u * u),
                                                        side * s[2] / 2 * ((1 - abs(u) ** 2.6) * (1 - abs(v) ** 2.6)) ** 0.55)) for u in steps] for v in steps], False, False)

    def leaf(self, mat, base, way, length, width, droop=0.8, n=6, blunt=1.3):
        q, way = Vector(base), Vector(way).normalized()
        side = way.cross(Vector((0, 0, 1))).normalized()
        rows = []
        for i in range(n + 1):
            half = 0.5 * width * max(0.02, math.sin(math.pi * (i / n) ** blunt)) ** 0.7
            lift = way.cross(side) * -0.25 * half
            rows.append([q - side * half + lift, q.copy(), q + side * half + lift])
            way = Matrix.Rotation(-droop / n, 3, side) @ way
            q = q + way * length / n
        self.loft(mat, rows, False, False)

    def drape(self, mat, c, width, left, right, r=0.012, wave=0.012, n=14):
        path = [(-r, -left * (1 - k / 6)) for k in range(6)] + [(-r * math.cos(a), r * math.sin(a)) for a in (math.pi * k / 6 for k in range(7))] + [(r, -right * k / 6) for k in range(1, 7)]
        self.loft(mat, [[Vector(c) + Vector((x + (wave * math.sin(9 * k / n + z * 5) + math.copysign(0.02, x)) * min(1, -4 * min(z, 0)), width * (k / n - 0.5), z))
                         for k in range(n + 1)] for x, z in path], False, False)

    def rock(self, mat, c, size, seed, detail=2):
        part = bmesh.new()
        for v in bmesh.ops.create_icosphere(part, subdivisions=detail, radius=1.0)["verts"]:
            v.co *= 1 + 0.4 * noise.noise(v.co * 1.3 + Vector((seed * 3.7, 0, 0)))
            v.co = Vector(c) + Vector(a * b for a, b in zip(v.co, size))
        self.add(part, mat)

    def door(self, mat, x, y, z, w, h, rail=0.055, inside=None):
        self.frame(mat, (x, y, z), (w - 0.004, h - 0.004), (0, 0, w - 2 * rail, h - 2 * rail), 0.02)
        self.box(inside or mat, (x, y + 0.004, z), (w - 2 * rail + 0.006, 0.006, h - 2 * rail + 0.006), r=0.001)

    def pull(self, x, y, z, length, upright=False, out=0.03, r=0.005):
        along = Vector((0, 0, length / 2) if upright else (length / 2, 0, 0))
        c, forward = Vector((x, y, z)), Vector((0, -out, 0))
        self.rod(METAL, bend([c - along, c - along + forward, c + along + forward, c + along], 0.012), r)

    def knob(self, mat, x, y, z, r=0.0105):
        self.turned(mat, (x, y, z), [(0.5 * r, 0), (0.5 * r, 0.8 * r), (r, 1.15 * r), (r, 1.7 * r), (0, 1.9 * r)], 16, (0, -1, 0))

    def bulb(self, c, r=0.03, down=False):
        way = (0, 0, -1) if down else (0, 0, 1)
        self.turned(METAL, c, [(0, 0), (0.45 * r, 0), (0.45 * r, 0.9 * r), (0, 0.9 * r)], 14, way)
        self.turned(BULB, c, [(0.4 * r, 0.9 * r), (0.55 * r, 1.3 * r), (0.95 * r, 2.0 * r), (r, 2.5 * r), (0.8 * r, 3.1 * r), (0.4 * r, 3.45 * r), (0, 3.5 * r)], 16, way)

    def fit(self, w, d, h):
        obj = super().fit(w, d, h)
        uv, grain = obj.data.uv_layers["UVMap"].data, obj.data.attributes["grain"]
        for face, along in zip(obj.data.polygons, [e.value for e in grain.data]):
            main = max(range(3), key=lambda i: abs(face.normal[i]))
            if along == max(i for i in range(3) if i != main):
                for i in face.loop_indices:
                    uv[i].uv = uv[i].uv[::-1]
        obj.data.attributes.remove(obj.data.attributes["grain"])
        obj.modifiers.new("even", "WEIGHTED_NORMAL").keep_sharp = True
        with bpy.context.temp_override(object=obj):
            bpy.ops.object.modifier_apply(modifier="even")
        return obj


def corners(w, d):
    return [(sx * w / 2, sy * d / 2) for sx, sy in product((-1, 1), (-1, 1))]


def chest(p, w, d, h, cols, rows):
    foot = 0.04
    p.box(WOOD, (0, 0.01, foot + (h - foot) / 2), (w, d - 0.02, h - foot))
    for x, y in corners(w - 0.06, d - 0.06):
        p.box(DARK, (x, y, foot / 2), (0.03, 0.03, foot))
    cell_w, cell_h = w / cols, (h - foot) / rows
    for col, row in product(range(cols), range(rows)):
        x, z = -w / 2 + (col + 0.5) * cell_w, foot + (row + 0.5) * cell_h
        p.box(PAINTED, (x, -d / 2 + 0.012, z), (cell_w - 0.02, 0.016, cell_h - 0.02))
        p.box(DARK, (x, -d / 2 + 0.004, z), (min(cell_w * 0.4, 0.12), 0.008, 0.015))


def shelf_unit(p, w, d):
    for side in (-1, 1):
        p.box(PAINTED, (side * (w / 2 - 0.01), 0, 1.01), (0.02, d, 2.02))
    p.box(PAINTED, (0, d / 2 - 0.0025, 1.01), (w - 0.04, 0.005, 2.02))
    for z in [*LEVELS, 2.02]:
        p.box(PAINTED, (0, -0.005, z - 0.01), (w - 0.04, d - 0.01, 0.02))


def bedstead(p, w, d, mattress, frame=WOOD):
    p.box(frame, (0, 0.0, 0.28), (w - 0.016, d - 0.08, 0.14))
    p.box(frame, (0, d / 2 - 0.02, 0.5), (w, 0.04, 1.0))
    p.box(frame, (0, 0.02 - d / 2, 0.19), (w, 0.04, 0.38))
    for x, y in corners(w - 0.058, d - 0.058):
        p.box(frame, (x, y, 0.107), (0.05, 0.05, 0.206))
    p.box(WHITE, (0, 0, 0.45), (*mattress, 0.20))
    p.box(WHITE, (0, d / 2 - 0.325, 0.60), (0.60, 0.36, 0.10))
    p.box(BLANKET, (0, -0.3, 0.57), (w - 0.11, 1.2, 0.04))


def bed():
    p = Piece()
    bedstead(p, 1.05, 2.09, (0.90, 2.00))
    return p.fit(1.05, 2.09, 1.00)


def guest_bed():
    p = Piece()
    bedstead(p, 1.50, 1.99, (1.35, 1.89))
    return p.fit(1.50, 1.99, 1.00)


def twin_bed():
    p = Piece()
    bedstead(p, 1.12, 1.99, (0.97, 1.89))
    return p.fit(1.12, 1.99, 1.00)


def king_bed():
    p = Piece()
    bedstead(p, 2.089, 2.111, (1.93, 2.02), PAINTED)
    return p.fit(2.089, 2.111, 1.00)


def armchair():
    p = Piece()
    for x, y in corners(0.70, 0.80):
        p.box(WOOD, (x, y, 0.05), (0.05, 0.05, 0.10))
    p.box(FABRIC, (0, 0, 0.20), (0.819, 0.959, 0.20))
    p.box(FABRIC, (0, 0.0095, 0.376), (0.489, 0.540, 0.15))
    p.box(FABRIC, (0, 0.3795, 0.655), (0.819, 0.20, 0.71))
    for side in (-1, 1):
        p.box(FABRIC, (side * 0.342, -0.1, 0.45), (0.135, 0.759, 0.30))
        p.box(FABRIC, (side * 0.3615, 0.2095, 0.805), (0.096, 0.14, 0.41))
    return p.fit(0.819, 0.959, 1.010)


def wardrobe():
    p = Piece()
    p.box(PAINTED, (0, 0.0025, 0.95), (0.78, 0.465, 1.90))
    for side in (-1, 1):
        p.box(PAINTED, (side * 0.1955, -0.239, 0.95), (0.388, 0.018, 1.86))
        p.ball(METAL, (side * 0.03, -0.255, 0.95), (0.01, 0.01, 0.01))
    return p.fit(0.78, 0.50, 1.90)


def toy_storage():
    p = Piece()
    for side in (-1, 1):
        p.box(PAINTED, (side * 0.485, 0.005, 0.28), (0.02, 0.41, 0.56))
    for z in (0.01, 0.19, 0.37, 0.55):
        p.box(PAINTED, (0, 0.005, z), (0.95, 0.41, 0.02))
    p.box(PAINTED, (0, 0.215, 0.28), (0.99, 0.01, 0.56))
    for col, row in product(range(3), range(3)):
        x, z = -0.475 + (col + 0.5) * 0.95 / 3, 0.07 + 0.18 * row
        p.box(PAINTED, (x, -0.004, z), (0.30, 0.42, 0.10))
        p.box(DARK, (x, -0.217, z + 0.02), (0.12, 0.006, 0.03))
    return p.fit(0.99, 0.44, 0.56)


def daybed():
    p = Piece()
    chest(p, 1.982, 1.042, 0.45, 3, 1)
    p.box(WOOD, (0, 0.505, 0.417), (1.99, 0.04, 0.826))
    for side in (-1, 1):
        p.box(WOOD, (side * 0.975, -0.02, 0.312), (0.04, 1.01, 0.616))
        p.box(WHITE, (side * 0.7, 0.3, 0.70), (0.35, 0.25, 0.10))
    p.box(WHITE, (0, 0, 0.55), (1.89, 0.97, 0.20))
    return p.fit(1.99, 1.05, 0.83)


def small_dresser():
    p = Piece()
    chest(p, 0.80, 0.48, 0.78, 1, 3)
    return p.fit(0.80, 0.48, 0.78)


def side_table():
    p = Piece()
    p.box(PAINTED, (0, 0, 0.435), (0.55, 0.55, 0.03))
    for x, y in corners(0.50, 0.50):
        p.box(PAINTED, (x, y, 0.21), (0.05, 0.05, 0.42))
    return p.fit(0.55, 0.55, 0.45)


def luggage_rack():
    p = Piece()
    for y in (-0.17, 0.17):
        p.box(WOOD, (0, y, 0.4635), (0.756, 0.025, 0.025))
        for lean in (-1, 1):
            p.box(METAL, (0, y, 0.2325), (math.hypot(0.68, 0.44), 0.019 + 0.002 * lean, 0.025), spin=lean * math.atan2(0.44, 0.68), axis="Y")
    for x in (-0.3, -0.15, 0.0, 0.15, 0.3):
        p.box(FABRIC, (x, 0, 0.4825), (0.06, 0.381, 0.013))
    return p.fit(0.756, 0.381, 0.489)


def floor_mirror():
    p = Piece()
    for side in (-1, 1):
        p.box(METAL, (side * 0.375, 0, 0.98), (0.03, 0.06, 1.96))
    for z in (0.015, 1.945):
        p.box(METAL, (0, 0, z), (0.72, 0.06, 0.03))
    p.box(MIRROR, (0, -0.02, 0.98), (0.72, 0.01, 1.90))
    p.box(DARK, (0, 0.02, 0.98), (0.72, 0.01, 1.90))
    return p.fit(0.78, 0.06, 1.96)


def reading_chair():
    p = Piece()
    for side in (-1, 1):
        p.box(WALNUT, (side * 0.32, 0, 0.02), (0.04, 0.82, 0.04))
        p.box(WALNUT, (side * 0.32, 0, 0.26), (0.04, 0.74, 0.04))
        p.box(WALNUT, (side * 0.32, -0.36, 0.14), (0.032, 0.04, 0.24))
        p.box(WALNUT, (side * 0.32, 0.37, 0.467), (0.032, 0.04, 0.926))
    p.box(FABRIC, (0, 0, 0.36), (0.60, 0.60, 0.12))
    p.box(FABRIC, (0, 0.35, 0.69), (0.60, 0.10, 0.62))
    return p.fit(0.68, 0.82, 1.00)


def nightstand():
    p = Piece()
    chest(p, 0.40, 0.48, 0.55, 1, 2)
    return p.fit(0.40, 0.48, 0.55)


def desk():
    p = Piece()
    p.box(WOOD, (0, 0, 0.735), (1.05, 0.50, 0.03))
    for x, y in corners(0.94, 0.42):
        p.box(PAINTED, (x, y, 0.36), (0.04, 0.04, 0.72))
    return p.fit(1.05, 0.50, 0.75)


def chair():
    p = Piece()
    for i in range(5):
        a = math.radians(90 + 72 * i)
        way = Vector((math.cos(a), math.sin(a), 0))
        p.box(METAL, way * 0.15 + Vector((0, 0, 0.065)), (0.30, 0.04, 0.03 - 0.002 * i), spin=a)
        p.cyl(DARK, way * 0.27 + Vector((0, 0, 0.02)), 0.02, 0.04)
    p.cyl(METAL, (0, 0, 0.25), 0.03, 0.34)
    p.box(FABRIC, (0, 0, 0.46), (0.50, 0.50, 0.08))
    p.box(DARK, (0, -0.27, 0.55), (0.06, 0.05, 0.20))
    p.box(FABRIC, (0, -0.24, 0.85), (0.48, 0.07, 0.70))
    p.box(FABRIC, (0, -0.24, 1.245), (0.30, 0.07, 0.09))
    for side in (-1, 1):
        p.box(DARK, (side * 0.28, 0, 0.63), (0.04, 0.30, 0.03))
        p.box(DARK, (side * 0.28, 0, 0.56), (0.03, 0.03, 0.14))
    return p.fit(0.62, 0.60, 1.29)


def bookshelf():
    p = Piece()
    shelf_unit(p, 0.80, 0.28)
    return p.fit(0.80, 0.28, 2.02)


def dresser():
    p = Piece()
    chest(p, 1.60, 0.48, 0.78, 2, 3)
    return p.fit(1.60, 0.48, 0.78)


def pc_tower():
    p = Piece()
    p.box(DARK, (0, 0.0075, 0.233), (0.23, 0.435, 0.466))
    p.box(METAL, (0, -0.215, 0.233), (0.23, 0.01, 0.466))
    p.box(SHINE, (0, -0.2225, 0.40), (0.03, 0.005, 0.03))
    for z in (0.30, 0.25):
        p.box(DARK, (0, -0.221, z), (0.15, 0.002, 0.02))
    return p.fit(0.23, 0.45, 0.466)


def figure_shelf():
    p = Piece()
    shelf_unit(p, 0.40, 0.28)
    return p.fit(0.40, 0.28, 2.02)


def books():
    p = Piece()
    i = 0
    for level, fill in zip(LEVELS, (0.37, 0.0, 0.25, -0.15)):
        x = -0.37
        while x + (w := (0.026, 0.032, 0.022, 0.03)[i % 4]) <= fill:
            h = 0.197 - 0.012 * (i % 3)
            p.box(BOOKS[i % len(BOOKS)], (x + w / 2, 0, level + h / 2), (w - 0.002, 0.129, h))
            x, i = x + w, i + 1
    return p.finish()


def figure(p, x, z, hair, outfit):
    for side in (-1, 1):
        p.box(DARK, (x + side * 0.009, 0, z + 0.007), (0.012, 0.016, 0.014))
        p.box(SKIN, (x + side * 0.0205, 0, z + 0.03), (0.012, 0.012, 0.022))
        p.ball(hair, (x + side * 0.032, 0.004, z + 0.062), (0.01, 0.01, 0.022))
        p.ball(EYE, (x + side * 0.0105, -0.0215, z + 0.062), (0.0065, 0.003, 0.009))
        p.ball(SHINE, (x + side * 0.0085, -0.0235, z + 0.066), (0.002, 0.001, 0.0025))
    p.cyl(outfit, (x, 0, z + 0.03), 0.021, 0.032, top=0.013)
    p.ball(SKIN, (x, 0, z + 0.066), (0.024, 0.024, 0.022))
    p.ball(hair, (x, 0.007, z + 0.073), (0.026, 0.026, 0.024))
    p.box(hair, (x, -0.019, z + 0.082), (0.034, 0.008, 0.008))


def figures():
    p = Piece()
    style = 0
    for level, count in zip(LEVELS[1:5], (3, 2, 3, 2)):
        for k in range(count):
            figure(p, (k - (count - 1) / 2) * 0.11, level, HAIRS[style % 6], OUTFITS[style % 7])
            style += 1
    return p.finish()


def monitor():
    p = Piece()
    p.box(DARK, (0, 0.091, 0.0075), (0.22, 0.182, 0.015))
    p.box(DARK, (0, 0.13, 0.1), (0.04, 0.03, 0.18))
    p.box(DARK, (0, 0.13, 0.204), (0.539, 0.02, 0.32))
    p.box(SCREEN, (0, 0.118, 0.204), (0.505, 0.004, 0.285))
    return p.finish((0.539, 0.182, 0.364), (-0.2695, 0.05, 0.75))


def keyboard():
    p = Piece()
    p.box(WHITE, (0, 0.0775, 0.008), (0.45, 0.155, 0.016))
    for row, col in product(range(4), range(12)):
        p.box(DARK, (-0.198 + 0.036 * col, 0.03 + 0.034 * row, 0.02), (0.03, 0.028, 0.008))
    return p.finish((0.45, 0.155, 0.024), (-0.225, -0.2, 0.75))


def lamp():
    p = Piece()
    p.cyl(WHITE, (0, 0, 0.006), 0.038, 0.012)
    p.cyl(WHITE, (0, 0, 0.07), 0.008, 0.12)
    p.cyl(SHADE, (0, 0, 0.167), 0.0635, 0.124, top=0.035)
    return p.finish((0.127, 0.127, 0.229), (-0.0635, -0.0635, 0.55))


def poster():
    p = Piece()
    p.box(WALNUT, (0, -0.003, 0.35), (0.50, 0.006, 0.70))
    p.box(WHITE, (0, -0.007, 0.35), (0.46, 0.002, 0.66))
    p.box(BLUE, (-0.08, -0.0085, 0.40), (0.20, 0.002, 0.30))
    p.ball(BLANKET, (0.1, -0.0085, 0.5), (0.09, 0.001, 0.09))
    p.box(SHADE, (0.0, -0.0085, 0.2), (0.30, 0.002, 0.08))
    return p.finish((0.50, None, 0.70), (-0.25, -0.0095, 0))


def wall_art():
    p = Piece()
    p.box(DARK, (0, -0.01, 0.705), (0.52, 0.02, 0.03))
    p.box(DARK, (0, -0.01, 0.015), (0.52, 0.02, 0.03))
    p.box(DARK, (-0.245, -0.01, 0.36), (0.03, 0.02, 0.66))
    p.box(DARK, (0.245, -0.01, 0.36), (0.03, 0.02, 0.66))
    p.box(WHITE, (0, -0.01, 0.36), (0.46, 0.012, 0.66))
    p.box(SHADE, (0, -0.017, 0.37), (0.34, 0.002, 0.50))
    p.box(BLUE, (0, -0.018, 0.212), (0.332, 0.002, 0.176))
    p.ball(BLANKET, (0.08, -0.018, 0.5), (0.05, 0.001, 0.05))
    return p.finish((0.52, None, 0.72), (-0.26, -0.02, 0))


def coat_hooks():
    p = Piece()
    p.box(PAINTED, (0, -0.008, 0.04), (0.60, 0.016, 0.08))
    for x in (-0.2, 0.0, 0.2):
        p.box(PAINTED, (x, -0.023, 0.04), (0.008, 0.014, 0.008))
        p.ball(PAINTED, (x, -0.024, 0.04), (0.016, 0.016, 0.016))
    return p.finish((0.60, None, 0.08), (-0.30, -0.04, 0))


def rug():
    p = Piece()
    p.box(RUG, (0, 0, 0.006), (1.0, 1.0, 0.012))
    p.box(RUG, (0, 0, 0.015), (0.8, 0.8, 0.006))
    p.box(BLANKET, (0, 0, 0.0185), (0.4, 0.4, 0.001))
    return p.finish((1.0, 1.0, None), (-0.5, -0.5, 0))


def vanity():
    p = Piece()
    p.box(PAINTED, (0, 0.018, 0.415), (0.60, 0.508, 0.83))
    p.box(CERAMIC, (0, 0.01, 0.856), (0.635, 0.532, 0.06))
    for z in (0.615, 0.225):
        p.box(PAINTED, (0, -0.244, z), (0.576, 0.016, 0.36))
        p.box(METAL, (0, -0.263, z), (0.14, 0.026, 0.014))
    return p.fit(0.635, 0.552, 0.886)


def toilet():
    p = Piece()
    p.box(CERAMIC, (0, 0.13, 0.125), (0.30, 0.46, 0.25))
    p.box(CERAMIC, (0, -0.075, 0.30), (0.36, 0.53, 0.20))
    p.box(CERAMIC, (0, -0.0875, 0.399), (0.447, 0.5745, 0.04))
    p.box(CERAMIC, (0, 0.2725, 0.498), (0.40, 0.196, 0.516))
    p.box(CERAMIC, (0, 0.2695, 0.766), (0.42, 0.21, 0.03))
    return p.fit(0.447, 0.749, 0.781)


def bathtub():
    p = Piece()
    for side in (-1, 1):
        p.box(CERAMIC, (0, side * 0.349, 0.178), (1.524, 0.07, 0.356))
        p.box(CERAMIC, (side * 0.727, 0, 0.178), (0.07, 0.628, 0.356))
    p.box(CERAMIC, (0, 0, 0.04), (1.384, 0.628, 0.08))
    p.box(CERAMIC, (0, 0.34, 0.354), (1.516, 0.08, 0.028))
    return p.fit(1.524, 0.768, 0.368)


def towel_rail():
    p = Piece()
    for side in (-1, 1):
        p.box(METAL, (side * 0.30, -0.006, 0.03), (0.04, 0.012, 0.06))
        p.box(METAL, (side * 0.30, -0.035, 0.03), (0.02, 0.058, 0.016))
    p.box(METAL, (0, -0.064, 0.03), (0.654, 0.024, 0.024))
    return p.finish((0.654, None, 0.060), (-0.327, -0.076, 0))


def shower():
    p = Piece()
    p.box(CERAMIC, (0, 0, 0.02), (1.524, 0.914, 0.04))
    p.box(CERAMIC, (0, -0.4265, 0.0595), (1.516, 0.053, 0.059))
    p.box(CERAMIC, (0, 0.442, 0.998), (1.464, 0.03, 1.916))
    for side in (-1, 1):
        p.box(CERAMIC, (side * 0.747, 0.0035, 0.998), (0.03, 0.907, 1.916))
    p.box(METAL, (0, 0.355, 1.75), (0.02, 0.15, 0.02))
    p.cyl(METAL, (0, 0.28, 1.735), 0.07, 0.03)
    return p.fit(1.524, 0.914, 1.956)


def sofa():
    p = Soft()
    for x, y in corners(1.98, 0.70):
        p.rod(WALNUT, [(x, y, 0.13), (x * 1.01, y * 1.03, 0)], [0.024, 0.014], 14)
    p.box(FABRIC, (0, 0, 0.205), (2.10, 0.80, 0.17), r=0.02)
    p.cushion(FABRIC, (0, 0.33, 0.46), (1.80, 0.20, 0.68), 0.05, 0, n=10)
    for side in (-1, 1):
        p.cushion(FABRIC, (side * 0.985, 0, 0.375), (0.21, 0.87, 0.51), 0.06, 0.01, seam=False)
        p.rod(FABRIC, [(side * 0.985 + x, -0.418, 0.375 + z) for x, z in loop(0.088, 0.238, 0.05)], 0.0045, 6)
    for x in (-0.585, 0, 0.585):
        p.cushion(FABRIC, (x, -0.11, 0.37), (0.58, 0.62, 0.16), 0.045, 0.022)
        p.cushion(FABRIC, (x, 0.165, 0.655), (0.57, 0.44, 0.16), 0.06, 0.03, Matrix.Rotation(math.radians(78), 3, "X"))
    for mat, x, turn in ((BLANKET, -0.68, 0.35), (WHITE, 0.69, -0.3)):
        p.pillow(mat, (x, -0.03, 0.645), (0.43, 0.43, 0.17), Matrix.Rotation(turn, 3, "Z") @ Matrix.Rotation(math.radians(66), 3, "X"))
    return p.fit(2.18, 0.88, 0.88)


def coffee_table():
    p = Soft()
    p.box(WOOD, (0, 0, 0.434), (0.90, 0.55, 0.032), r=0.01, corner=0.04)
    for y in (-0.2, 0.2):
        p.box(WOOD, (0, y, 0.393), (0.70, 0.02, 0.05), r=0.003)
    for x, y in corners(0.74, 0.40):
        p.rod(WOOD, [(x, y, 0.42), (x * 1.09, y * 1.12, 0.002)], [0.024, 0.015], 16)
        p.turned(METAL, (x * 1.09, y * 1.12, 0), [(0, 0), (0.016, 0), (0.0165, 0.03), (0, 0.03)], 16)
    for side in (-1, 1):
        p.box(WOOD, (side * 0.375, 0, 0.137), (0.026, 0.40, 0.022), r=0.003)
    for i in range(7):
        p.box(WOOD, (0, -0.18 + 0.06 * i, 0.154), (0.79, 0.044, 0.012), r=0.003)
    for i, (w, d, h, z) in enumerate(((0.29, 0.22, 0.022, 0.161), (0.27, 0.21, 0.016, 0.185), (0.23, 0.16, 0.028, 0.203))):
        p.box(WHITE, (-0.17, 0, z + h / 2), (w - 0.008, d - 0.006, h - 0.004), spin=0.1 * i, r=0.001)
        for up in (0, h - 0.002):
            p.box(BOOKS[(1, 3, 0)[i]], (-0.17, 0, z + up + 0.001), (w, d, 0.002), spin=0.1 * i, r=0.0005)
    p.turned(CERAMIC, (0.2, 0.02, 0.161), [(0, 0.004), (0.045, 0), (0.05, 0.006), (0.085, 0.035), (0.11, 0.075), (0.106, 0.076), (0.08, 0.04), (0.045, 0.012), (0, 0.01)])
    return p.fit(0.90, 0.55, 0.45)


def tv_stand():
    p = Soft()
    for x, y in corners(1.56, 0.28):
        p.rod(METAL, [(x, y, 0.12), (x * 1.02, y * 1.1, 0)], [0.014, 0.010], 14)
    for z in (0.12, 0.38):
        p.box(WALNUT, (0, 0, z), (1.80, 0.42, 0.02), r=0.004)
    for x in (-0.89, -0.32, 0.32, 0.89):
        p.box(WALNUT, (x, 0.005, 0.25), (0.018, 0.40, 0.243), r=0.002)
    p.box(COAL, (0, 0.2, 0.25), (1.76, 0.008, 0.24), r=0.001)
    p.box(WALNUT, (0, 0.02, 0.255), (0.62, 0.36, 0.014), r=0.002)
    for side in (-1, 1):
        p.box(COAL, (side * 0.605, -0.185, 0.25), (0.545, 0.006, 0.232), r=0.001)
        for half, i in product((-1, 1), range(11)):
            p.box(WALNUT, (side * 0.605 + half * (0.015 + 0.0245 * i), -0.196, 0.25), (0.0205, 0.016, 0.232), r=0.004)
    p.box(COAL, (-0.05, -0.03, 0.2805), (0.25, 0.18, 0.036), r=0.006)
    p.box(METAL, (0.18, -0.02, 0.278), (0.10, 0.10, 0.028), r=0.01)
    p.ball(BULB, (-0.15, -0.121, 0.28), (0.0025, 0.0015, 0.0025))
    for i, (h, k) in enumerate(((0.10, 1), (0.093, 2), (0.10, 4), (0.09, 0), (0.097, 5), (0.092, 3))):
        p.box(BOOKS[k], (-0.24 + 0.024 * i, -0.04, 0.131 + h / 2), (0.021, 0.14, h), r=0.002)
    return p.fit(1.80, 0.42, 0.39)


def tv():
    p = Soft()
    p.box(COAL, (0, -0.004, 0.3715), (1.23, 0.022, 0.697), r=0.004)
    p.box(OFF, (0, -0.0155, 0.376), (1.212, 0.003, 0.672), r=0.001)
    p.box(COAL, (0, 0.018, 0.27), (0.78, 0.03, 0.36), r=0.012)
    p.box(METAL, (0, -0.0165, 0.0285), (0.05, 0.002, 0.006), r=0.0005)
    p.ball(BULB, (0.56, -0.016, 0.0285), (0.002, 0.0015, 0.002))
    for side, y in product((-1, 1), (-0.036, 0.036)):
        p.rod(METAL, bend([(side * 0.46, 0, 0.06), (side * 0.47, y * 0.35, 0.02), (side * 0.50, y, 0.004)], 0.01), 0.004)
    return p.fit(1.23, 0.08, 0.72)


def floor_lamp():
    p = Soft()
    p.turned(METAL, (0, 0, 0), [(0, 0), (0.135, 0), (0.14, 0.004), (0.14, 0.012), (0.132, 0.019), (0.03, 0.026), (0.016, 0.04), (0.0105, 0.07), (0.0105, 0.72),
                                (0.015, 0.724), (0.015, 0.74), (0.0105, 0.744), (0.0105, 1.30), (0.016, 1.305), (0.016, 1.325), (0, 1.33)], 40)
    p.turned(SHADE, (0, 0, 1.30), [(0.172, 0), (0.175, 0.002), (0.133, 0.272), (0.13, 0.274), (0.128, 0.272), (0.169, 0.002), (0.172, 0)], 48)
    for r, z in ((0.1755, 1.303), (0.1332, 1.571)):
        p.rod(METAL, hoop(r, z, 48), 0.0022, 6)
    p.bulb((0, 0, 1.33), 0.032)
    for side in (-1, 1):
        p.rod(METAL, bend([(0, 0, 1.325), (side * 0.055, 0, 1.36), (side * 0.055, 0, 1.52), (0, 0, 1.575)], 0.05), 0.002, 6)
    for a in around(3):
        p.rod(METAL, [(0, 0, 1.575), (0.131 * math.cos(a + 0.5), 0.131 * math.sin(a + 0.5), 1.571)], 0.002, 6)
    p.turned(METAL, (0, 0, 1.572), [(0, 0), (0.012, 0), (0.012, 0.004), (0.004, 0.008), (0.009, 0.018), (0.006, 0.026), (0, 0.028)], 16)
    p.rod(METAL, bend([(0.012, 0, 1.335), (0.05, -0.03, 1.335), (0.05, -0.03, 1.21)], 0.004), 0.0012, 5)
    p.turned(METAL, (0.05, -0.03, 1.19), [(0, 0), (0.006, 0.004), (0.003, 0.022), (0, 0.024)], 10)
    return p.fit(0.35, 0.35, 1.60)


def house_plant():
    p = Soft()
    p.turned(CERAMIC, (0, 0, 0), [(0, 0), (0.135, 0), (0.15, 0.008), (0.165, 0.03), (0.160, 0.032), (0.145, 0.014), (0, 0.012)], 40)
    p.turned(CERAMIC, (0, 0, 0.012), [(0, 0), (0.11, 0), (0.12, 0.008), (0.15, 0.27), (0.158, 0.275), (0.16, 0.30), (0.155, 0.306), (0.146, 0.30), (0.142, 0.25)], 40)
    p.turned(SOIL, (0, 0, 0.262), [(0.144, 0), (0.10, 0.012), (0, 0.022)], 24)
    rng = np.random.default_rng(4)
    for i in range(26):
        a, r = rng.uniform(0, 6.28), 0.13 * rng.random() ** 0.5
        p.rock(SOIL, (r * math.cos(a), r * math.sin(a), 0.274), [rng.uniform(0.005, 0.011) for _ in range(3)], i, 1)

    def stem(k, z):
        a, t = 2.1 * k + 0.4, (z - 0.27) / 1.05
        return Vector(((0.03 + 0.06 * t + 0.012 * math.sin(5 * t + k)) * math.cos(a), (0.03 + 0.06 * t) * math.sin(a), z))

    for k, (top, count) in enumerate(((1.36, 30), (1.14, 24), (0.94, 17))):
        p.rod(WALNUT, [stem(k, 0.26 + (top - 0.26) * i / 8) for i in range(9)], [0.013 - 0.0011 * i for i in range(9)], 9)
        for i in range(count):
            t = i / (count - 1)
            a, tilt = 2.4 * i + 2.1 * k + rng.uniform(-0.3, 0.3), 0.15 + 1.05 * t ** 2 + rng.uniform(-0.12, 0.12)
            way = Vector((math.cos(a) * math.cos(tilt), math.sin(a) * math.cos(tilt), math.sin(tilt)))
            size = (0.205 - 0.09 * t ** 3) * rng.uniform(0.82, 1.08)
            base = stem(k, 0.52 + (top - 0.52) * t)
            p.rod(LEAVES[1], [base, base + way * 0.03], 0.0028, 5)
            p.leaf(LEAVES[t > 0.88], base + way * 0.03, way, size, size * rng.uniform(0.56, 0.68), rng.uniform(0.5, 1.2), n=8)
    return p.fit(0.50, 0.50, 1.50)


def fish(p, mat, c, turn, s=1.4):
    c, nose, up = Vector(c), Vector((math.cos(turn), math.sin(turn), 0)), Vector((0, 0, 1))
    across = nose.cross(up)
    p.loft(mat, [[c + s * (nose * t + across * w * math.cos(a) + up * h * math.sin(a)) for a in around(10)] for t, w, h in
                 ((0.036, 0.001, 0.002), (0.030, 0.006, 0.009), (0.016, 0.009, 0.015), (0, 0.009, 0.016), (-0.016, 0.006, 0.011), (-0.03, 0.002, 0.005))])
    for one, two in ((((-0.028, 0), (-0.036, 0.004), (-0.052, 0.018)), ((-0.028, 0), (-0.034, 0.0005), (-0.046, 0.006))),
                     (((-0.028, 0), (-0.036, -0.004), (-0.052, -0.018)), ((-0.028, 0), (-0.034, -0.0005), (-0.046, -0.006))),
                     (((0.012, 0.013), (-0.02, 0.008)), ((-0.002, 0.028), (-0.022, 0.018)))):
        p.loft(mat, [[c + s * (nose * t + up * h) for t, h in row] for row in (one, two)], False, False)
    for side in (-1, 1):
        p.ball(EYE, c + s * (up * 0.004 + nose * 0.025 + across * side * 0.0068), (0.003, 0.003, 0.003))


def fish_tank():
    p = Soft()
    p.box(COAL, (0, 0.01, 0.03), (1.16, 0.39, 0.06))
    p.box(WALNUT, (0, 0.01, 0.38), (1.20, 0.42, 0.64))
    p.box(WALNUT, (0, 0, 0.7125), (1.22, 0.46, 0.025), r=0.006)
    for side in (-1, 1):
        for x in (0.15, 0.4475):
            p.door(WALNUT, side * x, -0.21, 0.38, 0.295, 0.60)
        p.knob(METAL, side * 0.275, -0.219, 0.42, 0.0055)
        p.knob(METAL, side * 0.322, -0.219, 0.42, 0.0055)
    for z in (0.7375, 1.222):
        p.frame(COAL, (0, 0, z), (1.216, 0.456), (0, 0, 1.18, 0.42), 0.026, FLAT, corner=0.006)
    for side in (-1, 1):
        p.box(GLASS, (0, side * 0.219, 0.98), (1.20, 0.008, 0.48), r=0.001)
        p.box(GLASS, (side * 0.596, 0, 0.98), (0.008, 0.428, 0.48), r=0.001)
    p.box(BACKDROP, (0, 0.2235, 0.98), (1.19, 0.002, 0.47), r=0.0005)
    p.box(WATER, (0, 0, 0.965), (1.182, 0.426, 0.425), r=0.002)
    p.box(GRAVEL, (0, 0, 0.77), (1.178, 0.422, 0.05), r=0.004)
    rng = np.random.default_rng(7)
    for i in range(330):
        x, y, z = rng.uniform(-0.575, 0.575), rng.uniform(-0.2, 0.2), 0.0
        if i % 3 == 0:
            y, z = -0.203, rng.uniform(-0.04, 0)
        p.rock((GRAVEL, STONE, GRAVEL, PEBBLE)[i % 4], (x, y, 0.795 + 0.02 * (y + 0.2) + z), [rng.uniform(0.005, 0.0085) for _ in range(3)], i, 1)
    for i, (x, y, z, s) in enumerate(((0.30, 0.04, 0.837, 0.085), (0.40, -0.03, 0.82, 0.055), (0.20, -0.06, 0.812, 0.04), (-0.12, 0.08, 0.823, 0.06), (0.33, 0.06, 0.90, 0.05))):
        p.rock(STONE, (x, y, z), (s * 1.25, s, s), i + 2, 3)
    for x, y, high, wide, count in ((-0.46, 0.08, 0.34, 0.016, 13), (-0.34, 0.10, 0.27, 0.014, 11), (0.45, 0.10, 0.29, 0.015, 12), (0.06, 0.12, 0.24, 0.013, 10)):
        for i in range(count):
            a, lean = rng.uniform(0, 6.28), rng.uniform(1.2, 1.5)
            p.leaf(LEAVES[i % 3 == 0], (x + 0.02 * math.cos(a), y + 0.02 * math.sin(a), 0.79), (math.cos(a) * math.cos(lean), math.sin(a) * math.cos(lean), math.sin(lean)),
                   high * rng.uniform(0.6, 1), wide, rng.uniform(0.2, 0.7), blunt=0.8)
    for (x, y), i in product(((-0.24, -0.08), (0.02, -0.07), (0.46, -0.10)), range(11)):
        p.leaf(LEAVES[i > 7], (x, y, 0.79), (math.cos(2.4 * i), math.sin(2.4 * i), 0.5 + 0.1 * i), 0.055 + 0.004 * i, 0.03, 0.8, 4)
    for i, (*c, turn) in enumerate(((-0.20, -0.05, 1.02, 0.2), (0.05, 0.02, 1.08, 2.9), (0.16, -0.08, 0.95, 0.1), (-0.36, -0.09, 0.93, 3.3), (0.42, -0.02, 1.05, 2.8), (-0.05, -0.1, 0.90, -0.2))):
        fish(p, FISH[i % 2], c, turn)
    p.rod(COAL, [(0.55, 0.18, 0.82), (0.55, 0.18, 1.22)], 0.009, 12)
    p.box(COAL, (0.545, 0.175, 1.13), (0.06, 0.05, 0.13), r=0.006)
    p.box(BULB, (0, 0.02, 1.2265), (0.90, 0.07, 0.008), r=0.002)
    p.box(COAL, (0, 0, 1.255), (1.20, 0.44, 0.04), r=0.012)
    p.box(COAL, (0, -0.08, 1.2758), (0.42, 0.18, 0.006), r=0.002)
    p.box(METAL, (0, -0.155, 1.2785), (0.05, 0.012, 0.003), r=0.001)
    return p.fit(1.22, 0.46, 1.28)


def sideboard():
    p = Soft()
    for x, y in corners(1.36, 0.25):
        p.rod(WOOD, [(x, y, 0.17), (x * 1.05, y * 1.2, 0)], [0.022, 0.013], 16)
    p.box(WOOD, (0, 0, 0.17), (1.46, 0.27, 0.02), r=0.004)
    p.box(WOOD, (0, 0.012, 0.525), (1.584, 0.366, 0.69), r=0.004)
    p.box(WOOD, (0, 0, 0.889), (1.60, 0.40, 0.022), r=0.007)
    for side in (-1, 1):
        for x, knob in ((0.392, 0.503), (0.6595, 0.549)):
            p.box(WOOD, (side * x, -0.18, 0.525), (0.2635, 0.018, 0.676), r=0.004)
            p.knob(METAL, side * knob, -0.188, 0.60)
    for i in range(4):
        z = 0.2725 + 0.17 * i
        p.box(WOOD, (0, -0.18, z), (0.514, 0.018, 0.166), r=0.004)
        for x in (-0.13, 0.13):
            p.knob(METAL, x, -0.188, z)
    return p.fit(1.60, 0.40, 0.90)


def kitchen_counter():
    p = Soft()
    p.box(COAL, (0, 0.05, 0.05), (1.78, 0.51, 0.10), r=0.002)
    for x in (-0.891, -0.302, 0.302, 0.891):
        p.box(PAINTED, (x, 0.022, 0.4845), (0.018, 0.574, 0.769), r=0.002)
    for y, high in ((0.3, 0.76), (-0.25, 0.06)):
        p.box(PAINTED, (0, y, 0.867 - high / 2), (1.77, 0.016, high), r=0.002)
    p.box(PAINTED, (0, 0.022, 0.112), (1.764, 0.56, 0.018), r=0.002)
    p.frame(MARBLE, (0, 0, 0.89), (1.80, 0.64), (0, -0.01, 0.54, 0.40), 0.04, FLAT, 0.006)
    for side in (-1, 1):
        p.box(METAL, (side * 0.272, -0.01, 0.80), (0.01, 0.41, 0.150), r=0.002)
        p.box(METAL, (0, -0.01 + side * 0.202, 0.80), (0.54, 0.01, 0.148), r=0.002)
        p.door(PAINTED, side * 0.15, -0.276, 0.4875, 0.298, 0.755)
        p.pull(side * 0.035, -0.286, 0.72, 0.13, True)
    p.box(METAL, (0, -0.01, 0.727), (0.55, 0.42, 0.01), r=0.002)
    p.turned(METAL, (0, 0.02, 0.7325), [(0.022, 0), (0.024, 0.003), (0.04, 0.003), (0.043, 0)], 24)
    p.turned(COAL, (0, 0.02, 0.7325), [(0, 0.001), (0.0225, 0.001), (0.0225, 0)], 20)
    for x in (-0.75, -0.45):
        p.door(PAINTED, x, -0.276, 0.4875, 0.298, 0.755)
        p.pull(x + (0.115 if x < -0.6 else -0.115), -0.286, 0.72, 0.13, True)
    for z, h in ((0.778, 0.174), (0.5925, 0.187), (0.3705, 0.247), (0.177, 0.13)):
        p.box(PAINTED, (0.60, -0.276, z), (0.594, 0.02, h), r=0.003)
        p.pull(0.60, -0.286, z, 0.18)
    p.turned(METAL, (0, 0.235, 0.908), [(0, 0), (0.028, 0), (0.028, 0.006), (0.018, 0.012), (0.016, 0.05), (0, 0.05)], 24)
    p.rod(METAL, bend([(0, 0.235, 0.94), (0, 0.235, 1.168), (0, 0.04, 1.168), (0, 0.04, 1.06)], 0.085, 10), 0.0115, 14)
    p.turned(METAL, (0, 0.04, 1.045), [(0, 0), (0.011, 0), (0.0145, 0.004), (0.0145, 0.03), (0.0115, 0.034)], 16)
    p.rod(METAL, [(0.012, 0.235, 0.95), (0.045, 0.235, 0.955)], 0.008, 12)
    p.rod(METAL, [(0.040, 0.235, 0.953), (0.085, 0.222, 0.985)], [0.0065, 0.0045], 10)
    return p.fit(1.80, 0.64, 1.18)


def wall_cabinet():
    p = Soft()
    for x in (-0.891, -0.45, 0.45, 0.891):
        p.box(PAINTED, (x, 0.009, 0.39), (0.018, 0.296, 0.734), r=0.002)
    for z, w, d in ((0.03, 1.79, 0.297), (0.39, 0.88, 0.27), (0.75, 1.79, 0.297)):
        p.box(PAINTED, (0, 0.0125, z), (w, d, 0.018), r=0.002)
    p.box(PAINTED, (0, 0.1615, 0.39), (1.80, 0.007, 0.74), r=0.001)
    p.box(PAINTED, (0, -0.146, 0.0105), (1.786, 0.016, 0.021), r=0.003)
    for side in (-1, 1):
        for x, inside, hand in ((0.2235, GLASS, 0.028), (0.673, None, 0.476)):
            p.door(PAINTED, side * x, -0.151, 0.391, 0.4485, 0.736, inside=inside)
            p.pull(side * hand, -0.161, 0.16, 0.13, True, out=0.022)
        p.turned(BULB, (side * 0.45, 0.0, 0.0215), [(0, 0), (0.03, 0), (0.032, 0.003)], 20, (0, 0, -1))
        p.turned(STEEL_SIDE, (side * 0.45, 0.0, 0.0215), [(0.032, 0), (0.034, 0.005), (0.036, 0)], 20, (0, 0, -1))
    plate = [(0, 0.003), (0.05, 0), (0.06, 0.003), (0.11, 0.016), (0.108, 0.018), (0.06, 0.006), (0, 0.006)]
    for i in range(7):
        p.turned(CERAMIC, (-0.30, 0.02, 0.0395 + 0.007 * i), plate)
        p.turned(CERAMIC, (0.13, 0.02, 0.3995 + 0.007 * i), [(r * 0.78, z) for r, z in plate])
    for i in range(4):
        p.turned(CERAMIC, (-0.10, 0.02, 0.0395 + 0.02 * i), [(0, 0.002), (0.035, 0), (0.06, 0.02), (0.078, 0.05), (0.075, 0.05), (0.055, 0.022), (0, 0.006)])
    for i, x in enumerate((0.10, 0.21, 0.32)):
        mug(p, (CERAMIC, BLUE, BLANKET)[i], x, 0.0395)
        mug(p, (BLUE, CERAMIC, BLUE)[i], x - 0.44, 0.3995)
    for x in (0.27, 0.35):
        p.turned(GLASS, (x, 0.02, 0.3995), [(0, 0.004), (0.028, 0), (0.034, 0.12), (0.032, 0.12), (0.026, 0.008), (0, 0.008)], 20)
    return p.fit(1.80, 0.33, 0.76)


def mug(p, mat, x, z):
    p.turned(mat, (x, -0.02, z), [(0, 0), (0.035, 0), (0.039, 0.004), (0.041, 0.085), (0.039, 0.087), (0.037, 0.085), (0.035, 0.008), (0, 0.007)], 22)
    p.rod(mat, bend([(x + 0.038, -0.02, z + 0.07), (x + 0.064, -0.02, z + 0.068), (x + 0.064, -0.02, z + 0.022), (x + 0.037, -0.02, z + 0.02)], 0.018), 0.0045)


def fridge():
    p = Soft()
    p.box(COAL, (0, 0.06, 0.03), (0.86, 0.58, 0.06), r=0.004)
    p.box(STEEL_SIDE, (0, 0.045, 0.90), (0.906, 0.65, 1.72), r=0.008)
    p.box(COAL, (0, -0.283, 0.905), (0.88, 0.012, 1.68), r=0.001)
    for side in (-1, 1):
        p.box(METAL, (side * 0.2285, -0.312, 1.215), (0.451, 0.052, 1.09), r=0.012)
        p.rod(METAL, bend([(side * 0.045, -0.333, 0.80), (side * 0.045, -0.36, 0.82), (side * 0.045, -0.36, 1.58), (side * 0.045, -0.333, 1.60)], 0.02), 0.0095, 12)
        p.box(COAL, (side * 0.39, -0.26, 1.768), (0.08, 0.12, 0.022), r=0.004)
    for z, h in ((0.5225, 0.283), (0.2225, 0.305)):
        p.box(METAL, (0, -0.312, z), (0.908, 0.052, h), r=0.012)
        up = z + h / 2 - 0.05
        p.rod(METAL, bend([(-0.36, -0.333, up), (-0.34, -0.36, up), (0.34, -0.36, up), (0.36, -0.333, up)], 0.02), 0.0095, 12)
    p.frame(METAL, (-0.245, -0.340, 1.24), (0.20, 0.34), (0, 0, 0.176, 0.316), 0.012, corner=0.008)
    p.box(BLACK, (-0.245, -0.3385, 1.24), (0.178, 0.006, 0.318), r=0.001)
    p.box(SCREEN, (-0.245, -0.3425, 1.355), (0.13, 0.003, 0.05), r=0.001)
    p.turned(COAL, (-0.245, -0.352, 1.285), [(0, 0), (0.007, 0), (0.012, 0.03), (0, 0.03)], 14)
    p.box(COAL, (-0.245, -0.345, 1.245), (0.05, 0.006, 0.05), r=0.002)
    p.box(METAL, (-0.245, -0.351, 1.094), (0.165, 0.024, 0.008), r=0.002)
    return p.fit(0.91, 0.74, 1.78)


def stove():
    p = Soft()
    for x, y in corners(0.66, 0.46):
        p.turned(COAL, (x, y, 0), [(0, 0), (0.018, 0), (0.018, 0.03), (0, 0.03)], 14)
    p.box(STEEL_SIDE, (0, 0.03, 0.45), (0.750, 0.57, 0.85), r=0.004)
    p.box(METAL, (0, 0.0075, 0.880), (0.76, 0.615, 0.012), r=0.004)
    p.box(BLACK, (0, 0.02, 0.8855), (0.70, 0.53, 0.004), r=0.001)
    p.box(METAL, (0, -0.27, 0.826), (0.756, 0.06, 0.094), r=0.006)
    for x in (-0.30, -0.20, 0.0, 0.20, 0.30):
        p.turned(METAL, (x, -0.2995, 0.823), [(0.026, 0), (0.026, 0.004), (0.02, 0.005), (0.0185, 0.022), (0.016, 0.0245), (0, 0.0245)], 24, (0, -1, 0))
        p.box(COAL, (x, -0.3245, 0.835), (0.003, 0.003, 0.012), r=0.001)
    p.box(BLACK, (-0.1, -0.3005, 0.826), (0.085, 0.004, 0.034), r=0.001)
    p.box(BULB, (-0.1, -0.303, 0.826), (0.04, 0.0015, 0.010), r=0.0003)
    p.box(METAL, (0, -0.276, 0.5), (0.752, 0.05, 0.535), r=0.008)
    p.box(BLACK, (0, -0.3015, 0.47), (0.56, 0.004, 0.31), r=0.0015)
    p.rod(METAL, bend([(-0.31, -0.298, 0.72), (-0.31, -0.33, 0.72), (0.31, -0.33, 0.72), (0.31, -0.298, 0.72)], 0.02), 0.0105, 12)
    p.box(METAL, (0, -0.276, 0.13), (0.752, 0.05, 0.19), r=0.008)
    p.box(COAL, (0, -0.3, 0.205), (0.36, 0.006, 0.014), r=0.002)
    for x, y in ((-0.23, -0.10), (0.23, -0.10), (-0.23, 0.15), (0.23, 0.15), (0, 0.025)):
        big = 1.2 if y < 0 else 0.95
        p.turned(METAL, (x, y, 0.887), [(0.05 * big, 0), (0.047 * big, 0.004), (0.036 * big, 0.0055), (0.036 * big, 0.009), (0, 0.009)], 24)
        p.turned(COAL, (x, y, 0.8955), [(0.033 * big, 0), (0.034 * big, 0.003), (0.03 * big, 0.006), (0, 0.006)], 24)
    for x in (-0.23, 0, 0.23):
        p.rod(COAL, [(x + a, 0.025 + b, 0.9045) for a, b in loop(0.1075, 0.245, 0.012)], 0.0055, 6)
        for y, side in product((-0.10, 0.15, 0.025) if x else (0.025, -0.13, 0.18), (-1, 1)):
            p.rod(COAL, [(x + side * 0.1075, y, 0.9045), (x + side * 0.03, y, 0.9045)], 0.005, 6)
        for a, b in corners(0.215, 0.47):
            p.rod(COAL, [(x + a, 0.025 + b, 0.904), (x + a, 0.025 + b, 0.886)], 0.006, 6)
    return p.fit(0.76, 0.66, 0.91)


def range_hood():
    p = Soft()
    p.frame(METAL, (0, 0, 0.0275), (0.76, 0.50), (0, 0, 0.70, 0.44), 0.055, FLAT, 0.004)
    p.box(METAL, (0, 0, 0.045), (0.71, 0.45, 0.006), r=0.001)
    p.box(METAL, (0, 0, 0.145), (0.76, 0.50, 0.185), r=0.004, warp=lambda q: Vector((q.x * 0.36, 0.12 + q.y * 0.48, q.z)) if q.z > 0 else q)
    p.box(METAL, (0, 0.12, 0.3), (0.262, 0.23, 0.14), r=0.003)
    p.box(METAL, (0, 0.122, 0.482), (0.252, 0.22, 0.236), r=0.003)
    for side in (-1, 1):
        for i in range(11):
            p.box(METAL, (side * 0.17 + 0.0285 * (i - 5), 0.03, 0.034), (0.02, 0.32, 0.012), r=0.003)
        p.frame(METAL, (side * 0.17, 0.03, 0.032), (0.334, 0.35), (0, 0, 0.314, 0.33), 0.012, FLAT, 0.002)
        p.turned(BULB, (side * 0.27, -0.185, 0.041), [(0, 0.008), (0.022, 0.008), (0.024, 0)], 20, (0, 0, -1))
    p.box(BLACK, (0, -0.2495, 0.0275), (0.20, 0.004, 0.026), r=0.001)
    for i in range(5):
        p.turned(METAL, (-0.07 + 0.035 * i, -0.2505, 0.0275), [(0.006, 0), (0.006, 0.0025), (0, 0.003)], 14, (0, -1, 0))
    return p.fit(0.76, 0.50, 0.60)


def kitchen_island():
    p = Soft()
    p.box(COAL, (0, 0, 0.05), (1.06, 0.56, 0.10), r=0.002)
    p.box(PAINTED, (0, 0, 0.485), (1.12, 0.61, 0.77), r=0.003)
    p.box(WOOD, (0, 0, 0.89), (1.20, 0.75, 0.04), r=0.007, corner=0.012)
    for x, hand in ((-0.3725, 0.13), (0, 0.13), (0.3725, -0.13)):
        p.box(PAINTED, (x, -0.314, 0.785), (0.3685, 0.02, 0.146), r=0.003)
        p.pull(x, -0.324, 0.785, 0.13)
        p.door(PAINTED, x, -0.314, 0.41, 0.3725, 0.60)
        p.pull(x + hand, -0.324, 0.62, 0.13, True)
    for side in (-1, 1):
        p.frame(PAINTED, (side * 0.566, 0, 0.485), (0.60, 0.76), (0, 0, 0.47, 0.63), 0.014, Matrix.Rotation(math.pi / 2, 3, "Z") @ UP)
        p.frame(PAINTED, (side * 0.28, 0.311, 0.485), (0.55, 0.76), (0, 0, 0.43, 0.63), 0.014)
    p.rod(METAL, bend([(0.57, -0.2, 0.76), (0.592, -0.2, 0.76), (0.592, 0.2, 0.76), (0.57, 0.2, 0.76)], 0.012), 0.0055, 10)
    return p.fit(1.20, 0.75, 0.91)


def bar_stool():
    p = Soft()
    p.turned(FABRIC, (0, 0, 0.578), [(0, 0), (0.165, 0), (0.176, 0.008), (0.18, 0.03), (0.176, 0.05), (0.16, 0.063), (0.10, 0.071), (0, 0.073)], 40)
    for z in (0.584, 0.632):
        p.rod(FABRIC, hoop(0.1765, z), 0.004, 6)
    p.turned(WALNUT, (0, 0, 0.55), [(0, 0), (0.15, 0), (0.158, 0.006), (0.158, 0.022), (0.15, 0.028), (0, 0.028)], 40)
    for x, y in corners(0.20, 0.20):
        p.rod(WALNUT, [(x, y, 0.56), (x * 1.38, y * 1.38, 0.2), (x * 1.86, y * 1.86, 0.0)], [0.018, 0.016, 0.012], 14)
    p.rod(METAL, hoop(0.196, 0.2), 0.0075, 10)
    return p.fit(0.40, 0.40, 0.65)


def dining_table():
    p = Soft()
    p.box(WOOD, (0, 0, 0.726), (1.40, 0.80, 0.028), r=0.008, corner=0.03)
    for side in (-1, 1):
        p.box(WOOD, (0, side * 0.325, 0.672), (1.18, 0.022, 0.08), r=0.004)
        p.box(WOOD, (side * 0.615, 0, 0.672), (0.022, 0.60, 0.08), r=0.004)
    for x, y in corners(1.25, 0.67):
        out = Vector((math.copysign(0.013, x), math.copysign(0.013, y), 0))
        p.box(WOOD, (x, y, 0.356), (0.066, 0.066, 0.712), r=0.008, warp=lambda q, out=out: q if q.z > 0 else Vector((q.x * 0.6, q.y * 0.6, q.z)) + out)
    return p.fit(1.40, 0.80, 0.74)


def dining_chair():
    p = Soft()
    for side in (-1, 1):
        p.rod(WALNUT, [(side * 0.195, 0.235, 0), (side * 0.192, 0.205, 0.22), (side * 0.19, 0.19, 0.43), (side * 0.19, 0.205, 0.62), (side * 0.19, 0.235, 0.80), (side * 0.19, 0.25, 0.90)],
              [0.013, 0.016, 0.018, 0.017, 0.015, 0.013], 12)
        p.rod(WALNUT, [(side * 0.20, -0.215, 0), (side * 0.19, -0.20, 0.43)], [0.013, 0.018], 12)
        p.rod(WALNUT, [(side * 0.195, -0.205, 0.23), (side * 0.192, 0.20, 0.23)], 0.009, 10)
        p.box(WALNUT, (side * 0.19, 0, 0.415), (0.02, 0.37, 0.045), r=0.004)
        p.box(WALNUT, (0, side * 0.195, 0.415), (0.36, 0.02, 0.043), r=0.004)
    p.rod(WALNUT, [(-0.193, 0, 0.23), (0.193, 0, 0.23)], 0.009, 10)
    p.box(WALNUT, (0, -0.012, 0.443), (0.45, 0.45, 0.016), r=0.005, corner=0.04)
    p.cushion(FABRIC, (0, -0.018, 0.47), (0.41, 0.40, 0.04), 0.018, 0.012)
    for high, z in ((0.075, 0.905), (0.035, 0.56)):
        bow = [(x, 0.196 + (z - 0.56) * 0.155 + 0.022 * (1 - (x / 0.2) ** 2)) for x in (0.2 * (k / 5 - 1) for k in range(11))]
        p.loft(WALNUT, [[(x, y + a, z + b) for a, b in loop(0.009, high / 2, 0.006, 2)[:-1]] for x, y in bow])
    for x in (-0.124, -0.062, 0, 0.062, 0.124):
        p.box(WALNUT, (x, 0.222 + 0.022 * (1 - (x / 0.2) ** 2), 0.725), (0.026, 0.010, 0.31), spin=-0.153, axis="X", r=0.004)
    return p.fit(0.45, 0.51, 0.95)


def hanging_lamp():
    p = Soft()
    p.turned(SHADE, (0, 0, 0), [(0.222, 0), (0.225, 0.002), (0.219, 0.05), (0.198, 0.11), (0.155, 0.165), (0.09, 0.203), (0.04, 0.215), (0.04, 0.212), (0.088, 0.199),
                                (0.152, 0.161), (0.194, 0.107), (0.215, 0.049), (0.220, 0.002), (0.222, 0)], 48)
    p.rod(METAL, hoop(0.2235, 0.003, 48), 0.0025, 6)
    p.turned(METAL, (0, 0, 0.205), [(0, 0), (0.044, 0), (0.044, 0.012), (0.03, 0.022), (0.022, 0.04), (0.008, 0.05), (0, 0.05)], 28)
    p.bulb((0, 0, 0.205), 0.042, down=True)
    p.rod(COAL, [(0, 0, 0.25), (0, 0, 0.30)], 0.0035, 10)
    return p.fit(0.45, 0.45, 0.30)


def washing_machine():
    p = Soft()
    front = (0, -1, 0)
    for x, y in corners(0.58, 0.60):
        p.turned(COAL, (x, y, 0), [(0, 0), (0.025, 0), (0.025, 0.022), (0, 0.022)], 14)
    p.box(PAINTED, (0, 0.02, 0.485), (0.684, 0.74, 0.93), r=0.018)
    p.box(PAINTED, (0, 0.016, 0.9635), (0.69, 0.76, 0.033), r=0.010)
    p.box(COAL, (0, -0.351, 0.822), (0.65, 0.004, 0.004), r=0.001)
    p.box(PAINTED, (-0.215, -0.354, 0.886), (0.215, 0.012, 0.098), r=0.005)
    p.box(COAL, (-0.215, -0.360, 0.846), (0.15, 0.004, 0.012), r=0.001)
    p.turned(METAL, (0.0, -0.350, 0.886), [(0.042, 0), (0.042, 0.004), (0.034, 0.006), (0.031, 0.028), (0.027, 0.031), (0, 0.031)], 32, front)
    p.box(COAL, (0.0, -0.3815, 0.905), (0.003, 0.002, 0.016), r=0.0005)
    p.box(BLACK, (0.19, -0.352, 0.892), (0.20, 0.006, 0.062), r=0.002)
    p.box(BULB, (0.15, -0.3555, 0.895), (0.05, 0.0015, 0.016), r=0.0003)
    for i in range(4):
        p.turned(METAL, (0.215 + 0.018 * i, -0.355, 0.88), [(0.0055, 0), (0.0055, 0.002), (0, 0.003)], 12, front)
    middle = (0, -0.350, 0.47)
    p.turned(PAINTED, middle, [(0.262, 0), (0.26, 0.010), (0.25, 0.014), (0.235, 0.014)], 56, front)
    p.turned(METAL, middle, [(0.24, 0.010), (0.238, 0.026), (0.226, 0.036), (0.205, 0.036), (0.186, 0.024), (0.18, 0.012)], 56, front)
    p.turned(COAL, middle, [(0.182, 0.013), (0.165, 0.012), (0.158, 0.004), (0, 0.0035)], 48, front)
    for r, n in ((0.03, 6), (0.06, 12), (0.09, 18), (0.12, 24)):
        for a in around(n):
            p.turned(METAL, (r * math.cos(a), -0.3542, 0.47 + r * math.sin(a)), [(0.0055, 0), (0, 0.0012)], 6, front)
    p.turned(GLASS, middle, [(0.188, 0.018), (0.17, 0.030), (0.13, 0.036), (0.07, 0.034), (0, 0.032)], 48, front)
    p.box(METAL, (0.216, -0.388, 0.47), (0.026, 0.014, 0.11), r=0.006)
    p.box(PAINTED, (0.25, -0.352, 0.10), (0.11, 0.008, 0.09), r=0.003)
    return p.fit(0.69, 0.80, 0.98)


def drying_rack():
    p = Soft()
    for lean, y in ((-1, 0.275), (1, 0.262)):
        p.rod(METAL, bend([(lean * 0.40, -y, 0.885), (-lean * 0.42, -y, 0.012), (-lean * 0.42, y, 0.012), (lean * 0.40, y, 0.885)], 0.05), 0.0095, 12)
        for side in (-1, 1):
            p.rod(COAL, [(-lean * 0.42, side * 0.20, 0.012), (-lean * 0.42, side * 0.15, 0.012)], 0.012, 12)
    for side in (-1, 1):
        p.rod(COAL, [(0, side * 0.258, 0.442), (0, side * 0.283, 0.442)], 0.013, 14)
        a, b, across = Vector((side * 0.43, 0, 0.895)), Vector((side * 0.857, 0, 1.022)), Vector((0, 0.272, 0))
        p.rod(METAL, bend([a - across, b - across, b + across, a + across], 0.04), 0.008, 10)
        for t in (0.12, 0.29, 0.46, 0.63, 0.80):
            p.rod(METAL, [a.lerp(b, t) - across, a.lerp(b, t) + across], 0.0035, 7)
        for way in (-1, 1):
            p.rod(METAL, [a.lerp(b, 0.62) + across * way, (side * 0.26, way * 0.27, 0.70)], 0.005, 8)
    p.rod(METAL, [(x, y, 0.89) for x, y in loop(0.42, 0.272, 0.03)], 0.008, 10)
    bars = [-0.35 + 0.07 * i for i in range(11)]
    for x in bars:
        p.rod(METAL, [(x, -0.272, 0.89), (x, 0.272, 0.89)], 0.0035, 7)
    for i, (mat, wide, left, right, y) in enumerate(((BLUE, 0.46, 0.52, 0.47, 0), (WHITE, 0.40, 0.36, 0.40, 0.02), (BLANKET, 0.44, 0.56, 0.50, 0), (SHADE, 0.36, 0.33, 0.30, -0.03))):
        p.drape(mat, (bars[1 + 2 * i], y, 0.8935), wide, left, right, 0.006, 0.009)
    for i, y in enumerate((-0.17, -0.06, 0.06, 0.17)):
        p.drape((COAL, WHITE)[i // 2], (bars[9], y, 0.8935), 0.075, 0.20, 0.13, 0.006, 0.003, 5)
    return p.fit(1.73, 0.57, 1.03)


def coat_stand():
    p = Soft()
    p.turned(WALNUT, (0, 0, 0.10), [(0, 0), (0.024, 0.004), (0.027, 0.03), (0.022, 0.06), (0.018, 0.10), (0.017, 1.45), (0.022, 1.47), (0.022, 1.50), (0.015, 1.52), (0.010, 1.54), (0, 1.55)], 24)
    p.ball(WALNUT, (0, 0, 1.70), (0.027, 0.027, 0.027))
    for a in around(4):
        way = Vector((math.cos(a + math.pi / 4), math.sin(a + math.pi / 4), 0))
        path = bend([way * r + Vector((0, 0, z)) for r, z in ((0.01, 0.17), (0.10, 0.155), (0.19, 0.04), (0.30, 0.014))], 0.08, 6)
        p.rod(WALNUT, path, [0.017 - 0.004 * i / len(path) for i in range(len(path))], 12)
    for n, first, z, reach in ((6, math.pi / 6, 1.60, 0.155), (3, math.pi / 2, 1.28, 0.105)):
        for a in around(n):
            way = Vector((math.cos(a + first), math.sin(a + first), 0))
            path = [way * 0.01 + Vector((0, 0, z)), way * 0.7 * reach + Vector((0, 0, z - 0.02)), way * reach + Vector((0, 0, z + 0.55 * reach))]
            p.rod(WALNUT, bend(path, 0.04), 0.0085, 10)
            p.ball(WALNUT, path[-1], (0.013, 0.013, 0.013))
    c = Vector((0.0, -0.135, 0))
    shape = [(1.615, 0.045, 0.030), (1.585, 0.065, 0.045), (1.555, 0.135, 0.055), (1.51, 0.170, 0.062), (1.40, 0.172, 0.066), (1.22, 0.165, 0.066), (1.05, 0.178, 0.074),
             (0.90, 0.190, 0.082), (0.76, 0.200, 0.088), (0.755, 0.194, 0.082)]
    p.loft(FABRIC, [[c + Vector((w * math.cos(a) * (1 + f), d * math.sin(a) * (1 + 1.6 * f), z)) for a in around(44)
                     for f in (0.055 * min(1, max(0, 1.45 - z) * 1.8) * math.sin(8 * a + 2 * z),)] for z, w, d in shape])
    for side in (-1, 1):
        sleeve = bend([c + Vector(q) for q in ((side * 0.12, 0, 1.53), (side * 0.185, -0.005, 1.42), (side * 0.205, -0.02, 1.20), (side * 0.200, -0.035, 0.93))], 0.12, 5)
        p.rod(FABRIC, sleeve, [0.030, *(0.052 - 0.0012 * i for i in range(len(sleeve) - 1))], 14)
        p.rod(FABRIC, [c + Vector(q) for q in ((side * 0.052, 0.02, 1.605), (side * 0.060, -0.030, 1.590), (side * 0.030, -0.062, 1.545), (side * 0.014, -0.070, 1.49))], [0.012, 0.016, 0.014, 0.004], 8)
    p.rod(FABRIC, [c + Vector((0, -0.066 - 0.028 * (1.45 - z), z)) for z in (1.49, 1.38, 1.2, 1.0, 0.80)], 0.0035, 6)
    for z in (1.42, 1.28, 1.14, 1.0):
        p.knob(COAL, 0.018, c.y - 0.064 - 0.03 * (1.45 - z), z)
    p.turned(SHADE, (-0.135, 0.078, 1.655), [(0.105, 0), (0.107, 0.003), (0.062, 0.012), (0.056, 0.05), (0.045, 0.072), (0, 0.075)], 32, (-0.35, 0.35, 1))
    p.turned(COAL, (-0.135, 0.078, 1.655), [(0.0625, 0.013), (0.061, 0.03)], 32, (-0.35, 0.35, 1))
    p.drape(BLANKET, (0.125, 0.082, 1.60), 0.12, 0.55, 0.42, 0.014, 0.006, 8)
    return p.fit(0.50, 0.50, 1.75)


def standing_mirror():
    p = Soft()
    p.frame(METAL, (0, 0, 0.98), (0.78, 1.96), (0, 0, 0.724, 1.904), 0.044, r=0.006, corner=0.024)
    p.box(SILVER, (0, -0.010, 0.98), (0.728, 0.006, 1.908), r=0.002)
    p.box(COAL, (0, 0.012, 0.98), (0.73, 0.012, 1.91), r=0.002)
    for side in (-1, 1):
        p.box(COAL, (side * 0.30, 0.026, 1.90), (0.05, 0.012, 0.05), r=0.004)
        p.box(COAL, (side * 0.34, -0.004, 0.004), (0.05, 0.052, 0.008), r=0.003)
    return p.fit(0.78, 0.06, 1.96)


def charging_dock():
    p = Soft()
    for mat, profile in ((PAINTED, [(0.30, 0), (0.30, 0.018), (0.262, 0.045)]), (RING, [(0.262, 0.045), (0.242, 0.042)]), (DARK, [(0.242, 0.042), (0.13, 0.026), (0, 0.02)])):
        p.turned(mat, (0, 0, 0), profile, 28)
    return p.fit(0.60, 0.60, 0.045)


def shoot(name, middle, distance, way=(0.8, -1.0, 0.75)):
    cam.location = middle + Vector(way).normalized() * distance
    cam.rotation_euler = (middle - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = str(RENDERS / f"{name}.png")
    bpy.ops.render.render(write_still=True)
    print("rendered", scene.render.filepath)


PIECES = [bed, nightstand, desk, chair, bookshelf, dresser, pc_tower, figure_shelf, books, figures, monitor, keyboard, lamp, poster, rug,
          daybed, guest_bed, small_dresser, side_table, luggage_rack, floor_mirror, reading_chair, wall_art, coat_hooks, twin_bed, wardrobe, toy_storage,
          king_bed, armchair, vanity, toilet, bathtub, towel_rail, shower,
          sofa, coffee_table, tv_stand, tv, floor_lamp, house_plant, fish_tank, sideboard, kitchen_counter, wall_cabinet, fridge, stove, range_hood,
          kitchen_island, bar_stool, dining_table, dining_chair, hanging_lamp, washing_machine, drying_rack, coat_stand, standing_mirror, charging_dock]
asked = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
unknown = set(asked) - {build.__name__ for build in PIECES}
assert not unknown, f"no such piece: {sorted(unknown)}"

out_dir = ROOT / "sim" / "godot" / "models" / "furniture"
out_dir.mkdir(parents=True, exist_ok=True)
scene = bpy.context.scene
RENDERS.mkdir(parents=True, exist_ok=True)
scene.render.engine = "CYCLES"
scene.cycles.samples = 32
scene.view_settings.view_transform = "Standard"
scene.render.resolution_x = scene.render.resolution_y = 800
scene.world = bpy.data.worlds.new("World")
scene.world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.45, 0.48, 0.53, 1)
cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
bpy.context.collection.objects.link(cam)
scene.camera = cam
sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
sun.rotation_euler = (math.radians(50), 0, math.radians(30))
sun.data.energy = 1.5
bpy.context.collection.objects.link(sun)

built = []
for build in [b for b in PIECES if not asked or b.__name__ in asked]:
    obj = build()
    obj.name = obj.data.name = build.__name__
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    target = out_dir / f"{obj.name}.glb"
    tmp = target.with_suffix(".tmp.glb")
    try:
        bpy.ops.export_scene.gltf(filepath=str(tmp), export_format="GLB", export_materials="EXPORT", export_yup=True, use_selection=True)
        os.replace(tmp, target)
    finally:
        tmp.unlink(missing_ok=True)
    print("wrote", target)
    built.append(obj)

apply_set_materials(built, ROOT / "sim" / "godot" / "textures")
for obj in built:
    for other in built:
        other.hide_render = other is not obj
    shoot(obj.name, sum((Vector(c) for c in obj.bound_box), Vector()) / 8, 2.2 * obj.dimensions.length)
    if obj.name == "figures":
        shoot("figures_close", Vector((0, 0, LEVELS[1] + 0.05)), 0.5, (0.25, -1.0, 0.15))
