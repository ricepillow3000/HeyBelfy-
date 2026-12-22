"""Builds the furniture kit for Belfy's decorated bedroom: 34 glb files in sim/godot/models/furniture/.

Run: blender -b --factory-startup --python-exit-code 1 --python sim/blender/make_furniture.py
Every glb has the same rules: glTF Y is up, width is on X, depth is on Z, the back (the wall side) is toward -Z,
and the origin is the middle of the footprint on the floor. In Blender that means the back is +Y.
The desk chair is an exception: its wall is its desk's wall, so its seat faces -Z (the desk) and its backrest is on the +Z side.
The reading chair is not: it stands with its back to its wall, so its backrest is on -Z and its seat faces +Z.
Decor that sits on a piece shares that piece's origin, so Godot places it with the host's transform:
books sit inside the bookshelf box, figures inside the figure_shelf box, the monitor (toward the back) and the keyboard
(toward the front) stand on the desk top at y 0.75, the lamp stands on the nightstand top at y 0.55.
The wall pieces (poster, wall_art, coat_hooks, towel_rail) have their origin at the middle of the bottom edge on the wall plane, and the rug is centered for Godot to scale.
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
from mathutils import Matrix, Vector

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from textures import apply_set_materials

ROOT = pathlib.Path(__file__).resolve().parents[2]
RENDERS = ROOT / "sim" / "runs" / "furniture"

bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete()


def material(name, color, roughness=0.6):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*color, 1)
    mat.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = roughness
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


def shoot(name, middle, distance, way=(0.8, -1.0, 0.75)):
    cam.location = middle + Vector(way).normalized() * distance
    cam.rotation_euler = (middle - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = str(RENDERS / f"{name}.png")
    bpy.ops.render.render(write_still=True)
    print("rendered", scene.render.filepath)


PIECES = [bed, nightstand, desk, chair, bookshelf, dresser, pc_tower, figure_shelf, books, figures, monitor, keyboard, lamp, poster, rug,
          daybed, guest_bed, small_dresser, side_table, luggage_rack, floor_mirror, reading_chair, wall_art, coat_hooks, twin_bed, wardrobe, toy_storage,
          king_bed, armchair, vanity, toilet, bathtub, towel_rail, shower]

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
for build in PIECES:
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
