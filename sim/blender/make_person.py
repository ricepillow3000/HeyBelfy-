"""Builds friendly low-poly adults from simple shapes and exports them to sim/godot/models.

person.glb stands, person_sit.glb sits. person_<mood>.glb and person_b_<mood>.glb stand in a mood (happy, sad, calm),
in look a or look b (different clothes and hair), so a gallery can hold two different people with clear moods.
Run: blender -b --factory-startup --python-exit-code 1 --python sim/blender/make_person.py -- [--no-render] [--out file.glb] [--tag 1217-HB-346]
They face -Y in Blender, which is +Z in Godot. Feet are on the floor at the origin. Standing they are about 1.7 m tall.
Sitting, their bottom rests at 0.45 m, a chair seat, with knees forward.
Each render puts look a and look b side by side, seen from 3.5 m, in sim/runs/gallery with a .proof.txt card.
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
GALLERY = ROOT / "sim" / "runs" / "gallery"

parser = argparse.ArgumentParser()
parser.add_argument("--no-render", action="store_true")
parser.add_argument("--out", default=str(ROOT / "sim" / "godot" / "models" / "person.glb"))
parser.add_argument("--tag", default="1217-HB-346")
args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
BASE = pathlib.Path(args.out)

POSES = {
    "stand": {"pivot": (0, 0, 0.92), "lean": 0, "knee": (0.10, 0, 0.48), "ankle": (0.10, 0, 0.08), "elbow": (0.24, 0.02, 1.09),
              "wrist": (0.26, -0.01, 0.84)},
    "sit": {"pivot": (0, 0.02, 0.56), "lean": -8, "knee": (0.11, -0.42, 0.53), "ankle": (0.11, -0.44, 0.08), "elbow": (0.24, 0.0, 0.76),
            "wrist": (0.15, -0.24, 0.65)},
}
FACES = {"plain": {"head": 0, "mouth": "smile", "eyes": "dot", "brows": None, "shrug": 0}}
MOODS = {
    "happy": dict(POSES["stand"], lean=-4, elbow=(0.36, 0.03, 1.52), wrist=(0.47, 0.0, 1.69),
                  head=-10, mouth="open", eyes="arch", brows=(0.05, 0.05), shrug=0),
    "sad": dict(POSES["stand"], lean=14, elbow=(0.18, -0.10, 1.05), wrist=(0.13, -0.12, 0.81),
                head=30, mouth="frown", eyes="dot", brows=(0.042, 0.026), shrug=-0.04),
    "calm": dict(POSES["stand"], elbow=(0.23, 0.0, 1.08), wrist=(0.22, -0.04, 0.84),
                 head=-3, mouth="soft", eyes="rest", brows=None, shrug=0),
}
LOOKS = {
    "a": {"skin": (0.75, 0.42, 0.28), "hair": (0.07, 0.035, 0.02), "top": (0.85, 0.50, 0.08), "pants": (0.06, 0.12, 0.30),
          "shoes": (0.88, 0.88, 0.85), "long": False},
    "b": {"skin": (0.93, 0.66, 0.52), "hair": (0.62, 0.36, 0.10), "top": (0.10, 0.48, 0.40), "pants": (0.32, 0.28, 0.22),
          "shoes": (0.30, 0.06, 0.05), "long": True},
}
HIP = (0.085, 0, -0.03)
SHOULDER = (0.17, 0, 0.42)
NECK = Vector((0, 0, 0.5))
HEAD = Vector((0, 0, 0.655))
HEAD_R = (0.108, 0.112, 0.122)


def material(name, color, roughness):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*color, 1)
    bsdf.inputs["Roughness"].default_value = roughness
    return mat


def paints(look):
    l = LOOKS[look]
    return {"skin": material("Skin", l["skin"], 0.6), "hair": material("Hair", l["hair"], 0.5),
            "top": material("Sweater", l["top"], 0.85), "pants": material("Pants", l["pants"], 0.8),
            "shoes": material("Shoes", l["shoes"], 0.5), "dark": material("Dark", (0.01, 0.01, 0.015), 0.1),
            "pink": material("Cheeks", (1.0, 0.42, 0.55), 0.6)}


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


def part(name, pieces, matrix=Matrix()):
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
    obj.matrix_world = matrix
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


def flat_top(co):
    co.z = min(co.z, 0.0)


def line(m, points, r=0.0055):
    points = [on_face(x, z, -0.004) for x, z in points]
    return [(m["dark"], limb, a, b, r, r, 8) for a, b in zip(points, points[1:])]


def mouth(kind, m):
    if kind == "open":
        return [(m["dark"], ellipsoid, on_face(0, -0.048, -0.004), (0.042, 0.012, 0.03), 16, flat_top)]
    if kind == "frown":
        return line(m, [(x, -0.05 - 0.022 * (x / 0.034) ** 2) for x in (-0.034, -0.017, 0, 0.017, 0.034)], 0.0065)
    if kind == "soft":
        return line(m, [(x, -0.058 + 0.008 * (x / 0.024) ** 2) for x in (-0.024, -0.012, 0, 0.012, 0.024)], 0.0045)
    return [(m["dark"], ellipsoid, on_face(k * 0.005, -0.058 + 0.00025 * k * k, -0.002), (0.004,) * 3, 8) for k in range(-5, 6)]


def eye(kind, sign, m):
    if kind == "arch":
        return line(m, [(sign * 0.022, 0.0), (sign * 0.038, 0.017), (sign * 0.054, 0.0)])
    if kind == "rest":
        return line(m, [(sign * 0.024, 0.01), (sign * 0.038, 0.002), (sign * 0.052, 0.01)], 0.0045)
    return [(m["dark"], ellipsoid, on_face(sign * 0.038, 0.008, -0.004), (0.011, 0.008, 0.016), 12)]


def build(pose, mood=None, look="a", offset=(0, 0, 0)):
    p = MOODS[mood] if mood else dict(POSES[pose], **FACES["plain"])
    m = paints(look)
    offset = Vector(offset)
    pivot = Vector(p["pivot"]) + offset
    body = Matrix.Translation(pivot) @ Matrix.Rotation(math.radians(p["lean"]), 4, "X")
    head = body @ Matrix.Translation(NECK) @ Matrix.Rotation(math.radians(p["head"]), 4, "X") @ Matrix.Translation(-NECK)
    face = [(m["skin"], ellipsoid, HEAD, HEAD_R, 32), (m["skin"], ellipsoid, on_face(0, -0.015, -0.006), (0.014, 0.014, 0.016), 12)]
    hair = [(m["hair"], ellipsoid, HEAD + Vector((0, 0.012, 0.014)), (0.118, 0.124, 0.128), 32, haircut)]
    if LOOKS[look]["long"]:
        hair.append((m["hair"], ellipsoid, HEAD + Vector((0, 0.05, -0.1)), (0.122, 0.075, 0.17), 20))
    else:
        hair.append((m["hair"], ellipsoid, HEAD + Vector((0, 0.105, 0.075)), (0.05, 0.05, 0.05), 16))
    part("Hair", hair, head)
    for side, sign in (("L", 1), ("R", -1)):
        face.append((m["pink"], ellipsoid, on_face(sign * 0.058, -0.035, -0.002), (0.018, 0.006, 0.012), 12))
        part("Eye" + side, eye(p["eyes"], sign, m), head)
        if p["brows"]:
            inner, outer = p["brows"]
            part("Brow" + side, [(m["dark"], limb, on_face(sign * 0.02, inner, -0.006), on_face(sign * 0.056, outer, -0.006),
                                  0.0065, 0.0065, 8)], head)
    part("Head", face + mouth(p["mouth"], m) + [(m["skin"], limb, (0, 0, 0.47), (0, 0, 0.56), 0.05, 0.047)], head)
    part("Torso", [(m["top"], ellipsoid, (0, 0, 0.24), (0.15, 0.1, 0.25), 24, boxy, 0.25)], body)
    part("Hips", [(m["pants"], ellipsoid, (0, 0, 0.01), (0.14, 0.095, 0.12), 24, boxy)], body)
    for side, sign in (("L", 1), ("R", -1)):
        mirror = Vector((sign, 1, 1))
        hip = body @ (Vector(HIP) * mirror)
        knee, ankle = (Vector(p[k]) * mirror + offset for k in ("knee", "ankle"))
        part("Leg" + side, [(m["pants"], limb, hip, knee, 0.085, 0.065), (m["pants"], limb, knee, ankle, 0.065, 0.05),
                            (m["shoes"], ellipsoid, ankle + Vector((0, -0.04, -0.035)), (0.05, 0.11, 0.045), 16)])
        shoulder = body @ ((Vector(SHOULDER) + Vector((0, 0, p["shrug"]))) * mirror)
        elbow, wrist = (Vector(p[k]) * mirror + offset for k in ("elbow", "wrist"))
        hand = wrist + (wrist - elbow).normalized() * 0.04
        part("Arm" + side, [(m["top"], limb, shoulder, elbow, 0.058, 0.05), (m["top"], limb, elbow, wrist, 0.05, 0.043),
                            (m["skin"], ellipsoid, hand, (0.032, 0.036, 0.045), 16)])


def clear():
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj)
    for mesh in list(bpy.data.meshes):
        bpy.data.meshes.remove(mesh)
    for mat in list(bpy.data.materials):
        bpy.data.materials.remove(mat)


def render(path, people):
    clear()
    for person in people:
        build(*person)
    scene = bpy.context.scene
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=4)
    floor = bpy.data.objects.new("Floor", bpy.data.meshes.new("Floor"))
    bm.to_mesh(floor.data)
    bm.free()
    floor.data.materials.append(material("Floor", (0.55, 0.6, 0.68), 0.7))
    scene.collection.objects.link(floor)
    if any(person[0] == "sit" for person in people):
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((0.45, -0.06, 0.22)) @ Matrix.Diagonal((0.46, 0.46, 0.44, 1)))
        chair = bpy.data.objects.new("Chair", bpy.data.meshes.new("Chair"))
        bm.to_mesh(chair.data)
        bm.free()
        chair.data.materials.append(material("Seat", (0.25, 0.22, 0.2), 0.6))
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
    cam.location = (1.0, -3.4, 1.3)
    cam.rotation_euler = (Vector((0, 0, 0.9)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(cam)
    scene.camera = cam
    try:
        scene.render.engine = "BLENDER_EEVEE"
    except TypeError:
        scene.render.engine = "BLENDER_EEVEE_NEXT"
    scene.render.resolution_x, scene.render.resolution_y = 960, 720
    scene.view_settings.view_transform = "AgX"
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    print("rendered", path)


def model(mood, look):
    return BASE.with_name(f"{BASE.stem}{'_b' if look == 'b' else ''}_{mood}.glb")


OUTS = {("stand", None, "a"): BASE, ("sit", None, "a"): BASE.with_name(BASE.stem + "_sit.glb")}
OUTS.update({("stand", mood, look): model(mood, look) for look in LOOKS for mood in MOODS})

bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete()
temps = []
atexit.register(lambda: [t.unlink(missing_ok=True) for t in temps])
for (pose, mood, look), out in OUTS.items():
    clear()
    build(pose, mood, look)
    for obj in bpy.data.objects:
        obj.select_set(True)
    tmp = out.with_suffix(".tmp.glb")
    temps.append(tmp)
    bpy.ops.export_scene.gltf(filepath=str(tmp), export_format="GLB", export_apply=True, export_materials="EXPORT",
                              export_yup=True, use_selection=True)
    top = max((o.matrix_world @ v.co).z for o in bpy.data.objects for v in o.data.vertices)
    print(f"{out.name}: {top:.3f} m tall")

if not args.no_render:
    GALLERY.mkdir(parents=True, exist_ok=True)
    render(ROOT / "sim" / "runs" / "person_render.png", [("stand", None, "a", (-0.45, 0, 0)), ("sit", None, "a", (0.45, 0, 0))])
    for mood in MOODS:
        png = GALLERY / f"{args.tag}-mood-{mood}.png"
        render(png, [("stand", mood, "a", (-0.5, 0, 0)), ("stand", mood, "b", (0.5, 0, 0))])
        lines = [f"made by: {pathlib.Path(__file__).resolve()}"] + [f"from: {model(mood, look).resolve()}" for look in LOOKS]
        png.with_name(png.name + ".proof.txt").write_text("\n".join(lines) + "\n")

for out in OUTS.values():
    os.replace(out.with_suffix(".tmp.glb"), out)
    print("wrote", out)
