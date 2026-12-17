"""Builds a friendly low-poly adult from simple shapes and exports sim/godot/models/person.glb (standing) and person_sit.glb (sitting).

Run: blender -b --factory-startup --python-exit-code 1 --python sim/blender/make_person.py -- [--no-render] [--out file.glb]
They face -Y in Blender, which is +Z in Godot. Feet are on the floor at the origin. Standing they are about 1.7 m tall.
Sitting, their bottom rests at 0.45 m, a chair seat, with knees forward.
"""
import argparse
import atexit
import math
import os
import pathlib
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

ROOT = pathlib.Path(__file__).resolve().parents[2]
RENDER = str(ROOT / "sim" / "runs" / "person_render.png")

parser = argparse.ArgumentParser()
parser.add_argument("--no-render", action="store_true")
parser.add_argument("--out", default=str(ROOT / "sim" / "godot" / "models" / "person.glb"))
args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
OUTS = {"stand": pathlib.Path(args.out), "sit": pathlib.Path(args.out).with_name(pathlib.Path(args.out).stem + "_sit.glb")}

POSES = {
    "stand": {"pivot": (0, 0, 0.92), "lean": 0, "knee": (0.10, 0, 0.48), "ankle": (0.10, 0, 0.08), "elbow": (0.24, 0.02, 1.09),
              "wrist": (0.26, -0.01, 0.84)},
    "sit": {"pivot": (0, 0.02, 0.56), "lean": -8, "knee": (0.11, -0.42, 0.53), "ankle": (0.11, -0.44, 0.08), "elbow": (0.24, 0.0, 0.76),
            "wrist": (0.15, -0.24, 0.65)},
}
HIP = (0.085, 0, -0.03)
SHOULDER = (0.17, 0, 0.42)
HEAD = Vector((0, 0, 0.655))
HEAD_R = (0.108, 0.112, 0.122)


def material(name, color, roughness):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = color
    bsdf.inputs["Roughness"].default_value = roughness
    return mat


SKIN = material("Skin", (0.75, 0.42, 0.28, 1), 0.6)
HAIR = material("Hair", (0.07, 0.035, 0.02, 1), 0.5)
SWEATER = material("Sweater", (0.85, 0.50, 0.08, 1), 0.85)
PANTS = material("Pants", (0.06, 0.12, 0.30, 1), 0.8)
SHOES = material("Shoes", (0.88, 0.88, 0.85, 1), 0.5)
DARK = material("Dark", (0.01, 0.01, 0.015, 1), 0.1)
PINK = material("Cheeks", (1.0, 0.42, 0.55, 1), 0.6)


def ellipsoid(bm, center, radii, segments=24, shape=None, taper=0.0):
    made = bmesh.ops.create_uvsphere(bm, u_segments=segments, v_segments=segments // 2, radius=1.0)["verts"]
    for v in made:
        if shape:
            shape(v.co)
        wide = 1 + taper * v.co.z
        v.co = Vector((v.co.x * radii[0] * wide + center[0], v.co.y * radii[1] * wide + center[1], v.co.z * radii[2] + center[2]))
    return made


def limb(bm, p0, p1, r0, r1, segments=16):
    p0, p1 = Vector(p0), Vector(p1)
    axis = p1 - p0
    turn = Vector((0, 0, 1)).rotation_difference(axis).to_matrix().to_4x4()
    tube = bmesh.ops.create_cone(bm, cap_ends=False, segments=segments, radius1=r0, radius2=r1, depth=axis.length,
                                 matrix=Matrix.Translation((p0 + p1) / 2) @ turn)["verts"]
    return tube + ellipsoid(bm, p0, (r0,) * 3, segments) + ellipsoid(bm, p1, (r1,) * 3, segments)


def part(name, pieces, location=(0, 0, 0), lean=0.0):
    bm = bmesh.new()
    mats = []
    for mat, make, *make_args in pieces:
        if mat not in mats:
            mats.append(mat)
        for face in {f for v in make(bm, *make_args) for f in v.link_faces}:
            face.material_index = mats.index(mat)
            face.smooth = True
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    for mat in mats:
        mesh.materials.append(mat)
    obj = bpy.data.objects.new(name, mesh)
    obj.location = location
    obj.rotation_euler = (math.radians(lean), 0, 0)
    bpy.context.collection.objects.link(obj)
    return obj


def on_face(x, z, out=0.0):
    rx, ry, rz = HEAD_R
    return HEAD + Vector((x, -ry * math.sqrt(max(0.0, 1 - (x / rx) ** 2 - (z / rz) ** 2)) - out, z))


def haircut(co):
    if (co.y < -0.3 and co.z < 0.3 + 0.3 * co.x) or co.z < -0.45:
        co *= 0.8


def boxy(co):
    co.x, co.y, co.z = (math.copysign(abs(c) ** 0.6, c) for c in co)


def build(pose, offset=(0, 0, 0)):
    p = POSES[pose]
    offset = Vector(offset)
    pivot = Vector(p["pivot"]) + offset
    body = Matrix.Translation(pivot) @ Matrix.Rotation(math.radians(p["lean"]), 4, "X")
    upper = {"location": pivot, "lean": p["lean"]}
    smile = [(DARK, ellipsoid, on_face(k * 0.005, -0.058 + 0.00025 * k * k, -0.002), (0.004,) * 3, 8) for k in range(-5, 6)]
    face = [(SKIN, ellipsoid, HEAD, HEAD_R, 32), (SKIN, ellipsoid, on_face(0, -0.015, -0.006), (0.014, 0.014, 0.016), 12)] + smile
    part("Hair", [(HAIR, ellipsoid, HEAD + Vector((0, 0.012, 0.014)), (0.118, 0.124, 0.128), 32, haircut),
                  (HAIR, ellipsoid, HEAD + Vector((0, 0.105, 0.075)), (0.05, 0.05, 0.05), 16)], **upper)
    for side, sign in (("L", 1), ("R", -1)):
        face.append((PINK, ellipsoid, on_face(sign * 0.058, -0.035, -0.002), (0.018, 0.006, 0.012), 12))
        part("Eye" + side, [(DARK, ellipsoid, on_face(sign * 0.038, 0.008, -0.004), (0.011, 0.008, 0.016), 12)], **upper)
    part("Head", face + [(SKIN, limb, (0, 0, 0.47), (0, 0, 0.56), 0.05, 0.047)], **upper)
    part("Torso", [(SWEATER, ellipsoid, (0, 0, 0.24), (0.15, 0.1, 0.25), 24, boxy, 0.25)], **upper)
    part("Hips", [(PANTS, ellipsoid, (0, 0, 0.01), (0.14, 0.095, 0.12), 24, boxy)], **upper)
    for side, sign in (("L", 1), ("R", -1)):
        mirror = Vector((sign, 1, 1))
        hip = body @ (Vector(HIP) * mirror)
        knee, ankle = (Vector(p[k]) * mirror + offset for k in ("knee", "ankle"))
        part("Leg" + side, [(PANTS, limb, hip, knee, 0.085, 0.065), (PANTS, limb, knee, ankle, 0.065, 0.05),
                            (SHOES, ellipsoid, ankle + Vector((0, -0.04, -0.035)), (0.05, 0.11, 0.045), 16)])
        shoulder = body @ (Vector(SHOULDER) * mirror)
        elbow, wrist = (Vector(p[k]) * mirror + offset for k in ("elbow", "wrist"))
        hand = wrist + (wrist - elbow).normalized() * 0.04
        part("Arm" + side, [(SWEATER, limb, shoulder, elbow, 0.058, 0.05), (SWEATER, limb, elbow, wrist, 0.05, 0.043),
                            (SKIN, ellipsoid, hand, (0.032, 0.036, 0.045), 16)])


def clear():
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj)
    for mesh in list(bpy.data.meshes):
        bpy.data.meshes.remove(mesh)


bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete()
temps = []
atexit.register(lambda: [t.unlink(missing_ok=True) for t in temps])
for pose, out in OUTS.items():
    clear()
    build(pose)
    for obj in bpy.data.objects:
        obj.select_set(True)
    tmp = out.with_suffix(".tmp.glb")
    temps.append(tmp)
    bpy.ops.export_scene.gltf(filepath=str(tmp), export_format="GLB", export_apply=True, export_materials="EXPORT",
                              export_yup=True, use_selection=True)
    top = max((o.matrix_world @ v.co).z for o in bpy.data.objects for v in o.data.vertices)
    print(f"{pose}: {top:.3f} m tall")

if not args.no_render:
    clear()
    build("stand", Vector((-0.45, 0, 0)))
    build("sit", Vector((0.45, 0, 0)))
    scene = bpy.context.scene
    grey = material("Floor", (0.55, 0.6, 0.68, 1), 0.7)
    seat = material("Seat", (0.25, 0.22, 0.2, 1), 0.6)
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=4)
    floor = bpy.data.objects.new("Floor", bpy.data.meshes.new("Floor"))
    bm.to_mesh(floor.data)
    bm.free()
    floor.data.materials.append(grey)
    scene.collection.objects.link(floor)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((0.45, -0.06, 0.22)) @ Matrix.Diagonal((0.46, 0.46, 0.44, 1)))
    chair = bpy.data.objects.new("Chair", bpy.data.meshes.new("Chair"))
    bm.to_mesh(chair.data)
    bm.free()
    chair.data.materials.append(seat)
    scene.collection.objects.link(chair)
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    sun.data.energy = 3.0
    sun.rotation_euler = (math.radians(50), 0, math.radians(-30))
    scene.collection.objects.link(sun)
    scene.world = bpy.data.worlds.new("World")
    scene.world.use_nodes = True
    scene.world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.7, 0.8, 1.0, 1)
    scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.8
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    cam.data.lens = 50
    cam.location = (1.2, -3.6, 1.25)
    cam.rotation_euler = (Vector((0, 0, 0.8)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(cam)
    scene.camera = cam
    try:
        scene.render.engine = "BLENDER_EEVEE"
    except TypeError:
        scene.render.engine = "BLENDER_EEVEE_NEXT"
    scene.render.resolution_x, scene.render.resolution_y = 960, 720
    scene.view_settings.view_transform = "AgX"
    scene.render.filepath = RENDER
    bpy.ops.render.render(write_still=True)
    print("rendered", RENDER)

for pose, out in OUTS.items():
    os.replace(out.with_suffix(".tmp.glb"), out)
    print("wrote", out)
