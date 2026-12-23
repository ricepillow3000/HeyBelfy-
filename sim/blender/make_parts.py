"""Builds prototype 1 at true size: the 36 inch foil balloon with every part from John's shopping list taped where MJ drew it.

Run: blender -b --factory-startup --python-exit-code 1 --python sim/blender/make_parts.py -- [--out file.glb] [--render folder]
Leave out -b to look around inside Blender. +X is her nose, +Y her left, meters, her middle at (0, 0, 0).
SIZES are millimeters along her ring, up her skin and out from it: Pico 2 W datasheet, SparkFun SEN-14722, FEETECH FS0307
datasheet (shaft end down), Adafruit 3898 and 4654, John's OSEPP piezo (across, tall). The capacitor and switch aren't bought
yet, so those two are usual sizes. Places come from sim/runs/real_body/layout.json, the skin shape and the clay
spot from balance.py, so moving a part there moves it here. Node names are layout.json's names.
Each flap's origin sits on its motor shaft with local Z along the shaft, so turning it about Z flaps it.
"""
import argparse
import math
import os
import pathlib
import sys

import bpy
from mathutils import Matrix, Vector

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "sim" / "runs" / "real_body"))
import balance
import body

parser = argparse.ArgumentParser()
parser.add_argument("--out", default=str(ROOT / "sim" / "godot" / "models" / "belfy_parts.glb"))
parser.add_argument("--render")
args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])

SIZES = {
    "pico": (51, 21, 1),
    "sensor": (25.4, 25.4, 1.6),
    "motor": (20, 17.3, 8.3),
    "battery": (36, 17, 7.8),
    "booster": (17.8, 11.3, 5.6),
    "buzzer": (9, 5.5),
    "capacitor": (6.3, 11),
    "switch": (8.5, 3.7, 3.5),
}
WIRE_ACROSS = 0.0008
CLAY_G_PER_CM3 = 1.7
VALUES = body.load()
RADIUS = VALUES["body_radius_m"]
BELOW = balance.LAYOUT["ring_below_seam_m"]
OUT, LEAN = balance.skin(RADIUS, BELOW)
AROUND = {p["name"]: p["around_deg"] for p in balance.LAYOUT["parts"]}
FLAP = balance.LAYOUT["flap"]

bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete()


def material(name, color, roughness=0.5, metallic=0.0, alpha=1.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*color, 1)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Alpha"].default_value = alpha
    mat.diffuse_color = (*color, alpha)
    return mat


FOIL = material("Foil", (0.75, 0.77, 0.8), 0.18, 1.0)
BOARD_GREEN = material("PicoGreen", (0.02, 0.3, 0.1))
BOARD_RED = material("SparkFunRed", (0.6, 0.02, 0.02))
BLACK = material("Black", (0.02, 0.02, 0.02), 0.35)
METAL = material("Metal", (0.8, 0.8, 0.8), 0.3, 1.0)
MOTOR_BLUE = material("MotorBlue", (0.03, 0.15, 0.7), 0.3)
WHITE = material("White", (0.9, 0.9, 0.9))
MYLAR = material("Mylar", (0.55, 0.75, 1.0), 0.15, 0.0, 0.55)
CELL = material("Battery", (0.85, 0.45, 0.05), 0.4)
BOOST = material("Booster", (0.35, 0.1, 0.65))
CLAY = material("Clay", (0.75, 0.45, 0.3), 0.9)


def spot(around_deg, slide_mm=0.0, up_mm=0.0, lift_mm=0.0):
    """Where a part sits on her skin: X along the ring to her left, Y up the skin, Z straight out."""
    around, lean = math.radians(around_deg), math.radians(LEAN)
    out = Vector((math.cos(lean) * math.cos(around), math.cos(lean) * math.sin(around), -math.sin(lean)))
    along = Vector((-math.sin(around), math.cos(around), 0))
    up = out.cross(along)
    at = Vector((OUT * math.cos(around), OUT * math.sin(around), -BELOW)) + (along * slide_mm + up * up_mm + out * lift_mm) / 1000
    turn = Matrix((along, up, out)).transposed().to_4x4()
    return Matrix.Translation(at) @ turn


def finish(obj, name, place, mats):
    obj.name = obj.data.name = name
    obj.matrix_world = place
    for mat in mats:
        obj.data.materials.append(mat)
    return obj


def box(name, size_mm, place, mat):
    bpy.ops.mesh.primitive_cube_add(size=1)
    obj = bpy.context.object
    obj.data.transform(Matrix.Diagonal((*(s / 1000 for s in size_mm), 1)))
    return finish(obj, name, place, [mat])


def can(name, across_mm, tall_mm, place, mat):
    bpy.ops.mesh.primitive_cylinder_add(radius=across_mm / 2000, depth=tall_mm / 1000, vertices=32)
    return finish(bpy.context.object, name, place, [mat])


def merge(name, parts):
    """One node per real part, keeping the first piece's origin."""
    bpy.ops.object.select_all(action="DESELECT")
    for part in parts:
        part.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    parts[0].name = parts[0].data.name = name
    return parts[0]


def lathe(name, mat, rings=48, around=96):
    points = [(RADIUS * math.sqrt(max(math.cos(a), 0)), math.copysign(balance.drop(RADIUS, abs(a), 60), a))
              for a in (math.pi * (k / rings - 0.5) for k in range(1, rings))]
    top = balance.half_thick(RADIUS)
    verts = [(0, 0, -top)] + [(r * math.cos(t), r * math.sin(t), z) for r, z in points
                              for t in (2 * math.pi * k / around for k in range(around))] + [(0, 0, top)]
    rows = len(points)
    faces = [(0, 1 + (k + 1) % around, 1 + k) for k in range(around)]
    faces += [(1 + r * around + k, 1 + r * around + (k + 1) % around, 1 + (r + 1) * around + (k + 1) % around, 1 + (r + 1) * around + k)
              for r in range(rows - 1) for k in range(around)]
    last = 1 + (rows - 1) * around
    faces += [(last + k, last + (k + 1) % around, len(verts) - 1) for k in range(around)]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.shade_smooth()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    return finish(obj, name, Matrix.Identity(4), [mat])


def pico():
    at, (long, wide, thick) = AROUND["pico"], SIZES["pico"]
    low = -(SIZES["sensor"][1] + wide) / 2 - 2
    return merge("pico", [
        box("pico", SIZES["pico"], spot(at, 0, low, thick / 2), BOARD_GREEN),
        box("usb", (5.6, 7.5, 2.6), spot(at, long / 2 - 1.5, low, thick + 1.3), METAL),
        box("chip", (7, 7, 0.9), spot(at, 2, low, thick + 0.45), BLACK),
        box("wifi", (12, 10, 1.8), spot(at, -12, low, thick + 0.9), METAL)])


def sensor(name, around):
    thick = SIZES["sensor"][2]
    return merge(name, [box(name, SIZES["sensor"], spot(around, 0, 0, thick / 2), BOARD_RED),
                        box("eye", (4.9, 2.5, 1.56), spot(around, 0, 0, thick + 0.78), BLACK)])


def motor(corner):
    around, (_, tall, thick) = AROUND[f"motor_{corner}"], SIZES["motor"]
    shaft = spot(around, 5, -tall / 2 - 1.5, thick / 2) @ Matrix.Rotation(math.radians(90), 4, "X")
    return merge(f"motor_{corner}", [box(f"motor_{corner}", SIZES["motor"], spot(around, 0, 0, thick / 2), MOTOR_BLUE),
                                     can("shaft", 4, 3, shaft, WHITE)])


def flap(corner):
    around, (_, tall, thick) = AROUND[f"flap_{corner}"], SIZES["motor"]
    place = spot(around, 5, -tall / 2 - 3, thick / 2) @ Matrix.Rotation(math.radians(-90), 4, "X")
    obj = box(f"flap_{corner}", (0.5, 1000 * FLAP["long_m"], 1000 * FLAP["tall_m"]), place, MYLAR)
    obj.data.transform(Matrix.Translation((0, -FLAP["starts_m"] - FLAP["long_m"] / 2, 0)))
    horn = box("horn", (2, 1000 * FLAP["starts_m"] + 8, 3), place, WHITE)
    horn.data.transform(Matrix.Translation((0, -FLAP["starts_m"] / 2 - 0.004, 0)))
    return merge(f"flap_{corner}", [obj, horn])


def wire():
    bpy.ops.mesh.primitive_torus_add(major_radius=OUT + WIRE_ACROSS, minor_radius=WIRE_ACROSS, major_segments=128, minor_segments=8)
    return finish(bpy.context.object, "wire", Matrix.Translation((0, 0, -BELOW)), [BLACK])


def clay():
    parts = balance.places(VALUES, 0), balance.places(VALUES, 1)
    grams = sum(VALUES["lift_g"] - sum(p[0] for p in end) for end in parts) / 2
    middle = [tuple(sum(v) / 2 for v in zip(*pair)) for pair in zip(*parts)]
    forward, left = (cm / 100 for cm in balance.clay_spot(middle, grams))
    across = (6 * grams / CLAY_G_PER_CM3 / math.pi) ** (1 / 3) / 100 * 1.4
    bpy.ops.mesh.primitive_uv_sphere_add(radius=across / 2, segments=24, ring_count=12)
    obj = bpy.context.object
    obj.data.transform(Matrix.Diagonal((1, 1, 0.5, 1)))
    print(f"clay {grams:.1f} g, {100 * forward:.1f} cm forward, {100 * left:.1f} cm left of her belly middle")
    return finish(obj, "clay", Matrix.Translation((forward, left, -balance.half_thick(RADIUS) - across / 4)), [CLAY])


CORNERS = ("front_left", "front_right", "back_left", "back_right")
lathe("Body", FOIL)
pico()
sensor("sensor1", AROUND["pico"])
can("buzzer", *SIZES["buzzer"], spot(AROUND["pico"], -38, -20, SIZES["buzzer"][1] / 2), BLACK)
sensor("sensor2", AROUND["sensor2"])
box("switch", SIZES["switch"], spot(AROUND["switch"], 0, 0, SIZES["switch"][2] / 2), BLACK)
can("capacitor", *SIZES["capacitor"], spot(AROUND["switch"], 12, 0, SIZES["capacitor"][0] / 2) @ Matrix.Rotation(math.pi / 2, 4, "X"), METAL)
for corner in CORNERS:
    motor(corner)
    flap(corner)
box("battery", SIZES["battery"], spot(AROUND["battery"], 0, 0, SIZES["battery"][2] / 2), CELL)
box("booster", SIZES["booster"], spot(AROUND["booster"], 0, 0, SIZES["booster"][2] / 2), BOOST)
wire()
clay()

tmp = pathlib.Path(args.out).with_suffix(".tmp.glb")
bpy.ops.object.select_all(action="SELECT")
bpy.ops.export_scene.gltf(filepath=str(tmp), export_format="GLB", export_apply=True, export_yup=True, use_selection=True)
os.replace(tmp, args.out)
print("wrote", args.out)

SHOTS = {"front_left": (0.95, 0.75, 0.12), "from_below": (0.55, -0.35, -1.05), "nose": (0.75, 0.16, -0.12), "from_above": (0.001, 0, 1.5)}


def light(name, at, energy, size):
    data = bpy.data.lights.new(name, "AREA")
    data.energy, data.size = energy, size
    obj = bpy.data.objects.new(name, data)
    obj.matrix_world = Matrix.Translation(at) @ (-Vector(at)).to_track_quat("-Z", "Y").to_matrix().to_4x4()
    bpy.context.collection.objects.link(obj)


light("Key", (1.6, 1.2, 1.4), 22, 1.5)
light("Fill", (1.2, -1.6, 0.4), 9, 1.5)
light("Under", (0.3, 0.3, -1.6), 12, 1.2)
scene = bpy.context.scene
scene.world = bpy.data.worlds.new("World")
scene.view_settings.view_transform = "Standard"
scene.world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.55, 0.65, 0.8, 1)
scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.6
eye = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
eye.data.lens = 45
bpy.context.collection.objects.link(eye)
scene.camera = eye
scene.render.resolution_x, scene.render.resolution_y = 1600, 1000

if args.render:
    scene.render.engine = "BLENDER_EEVEE"
    for name, at in SHOTS.items():
        look = Vector((0.3, 0.06, -0.06)) if name == "nose" else Vector((0, 0, -0.03))
        eye.matrix_world = Matrix.Translation(at) @ (look - Vector(at)).to_track_quat("-Z", "Y").to_matrix().to_4x4()
        scene.render.filepath = str(pathlib.Path(args.render).resolve() / f"parts_{name}.png")
        bpy.ops.render.render(write_still=True)
        print("rendered", scene.render.filepath)
